import asyncio
import logging
from datetime import datetime, timedelta
from typing import Optional
from playwright.async_api import async_playwright
from sqlalchemy.orm import Session
from backend.database.base import SessionLocal
from backend.models.instagram import InstagramAccount, Post
from backend.models.content import Comment, Message, Conversation
from backend.core.config import settings
from backend.core.security import decrypt

logger = logging.getLogger(__name__)

# Global scraper instances (in production, use a proper task queue like Celery)
_scrapers: dict[int, dict] = {}


def start_scraping(
    account_id: int,
    username: str,
    password: str,
    user_id: int
) -> None:
    """
    Launch background Playwright scraping task.
    
    In production, this should use:
    - Celery + Redis for task queue
    - APScheduler for periodic collection
    
    For now, we store scraper state and run the loop.
    """
    if account_id in _scrapers:
        logger.warning(f"Scraper already running for account {account_id}")
        return

    _scrapers[account_id] = {
        "running": True,
        "started_at": datetime.utcnow(),
        "username": username,
        "user_id": user_id
    }

    try:
        asyncio.run(_scrape_loop(account_id, username, password, user_id))
    except Exception as e:
        logger.error(f"Scraper error for account {account_id}: {str(e)}")
        if account_id in _scrapers:
            del _scrapers[account_id]


async def _scrape_loop(
    account_id: int,
    username: str,
    password: str,
    user_id: int
) -> None:
    """
    Main scraping loop - runs until session expires or stopped.
    Collects comments from recent posts and DMs.
    """
    db = SessionLocal()
    try:
        async with async_playwright() as p:
            # Launch browser in headless mode
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context()
            page = await context.new_page()

            # Login to Instagram
            try:
                await _instagram_login(page, username, password)
            except Exception as e:
                logger.error(f"Instagram login failed: {str(e)}")
                await browser.close()
                return

            # Scraping loop - runs for 15 minutes
            session_started = datetime.utcnow()
            session_expires = session_started + timedelta(
                minutes=settings.INSTAGRAM_SESSION_EXPIRE_MINUTES
            )

            while datetime.utcnow() < session_expires and account_id in _scrapers:
                try:
                    # Collect recent post comments
                    await _scrape_post_comments(page, account_id, username, user_id, db)

                    # Collect new DMs
                    await _scrape_messages(page, account_id, username, user_id, db)

                    # Wait before next collection (60 seconds)
                    await asyncio.sleep(60)

                except Exception as e:
                    logger.error(f"Error in scrape loop: {str(e)}")
                    await asyncio.sleep(5)

            await browser.close()

    finally:
        db.close()
        if account_id in _scrapers:
            del _scrapers[account_id]
            # Update DB status to stopped
            db = SessionLocal()
            account = db.query(InstagramAccount).filter(
                InstagramAccount.id == account_id
            ).first()
            if account:
                account.monitoring_status = "stopped"
                db.commit()
            db.close()


async def _instagram_login(page, username: str, password: str) -> None:
    """
    Login to Instagram using Playwright.
    Handles:
    - Navigation to Instagram
    - Username/password entry
    - 2FA (if needed, minimal support)
    """
    await page.goto("https://www.instagram.com/accounts/login/")
    await page.wait_for_load_state("networkidle")

    # Enter credentials
    await page.fill('input[name="username"]', username)
    await page.fill('input[name="password"]', password)
    await page.click('button[type="button"]')

    # Wait for post-login page
    try:
        await page.wait_for_url("https://www.instagram.com/", timeout=10000)
    except Exception:
        logger.warning("Login might have triggered 2FA or other verification")
        # In production, add SMS/email 2FA handling here
        raise


async def _scrape_post_comments(
    page,
    account_id: int,
    username: str,
    user_id: int,
    db: Session
) -> None:
    """
    Navigate to user's recent posts and collect all comments.
    Stores in Comment table.
    """
    try:
        # Navigate to user's profile
        await page.goto(f"https://www.instagram.com/{username}/")
        await page.wait_for_load_state("networkidle")

        # Scroll to load posts
        await page.evaluate("window.scrollBy(0, document.body.scrollHeight)")
        await asyncio.sleep(2)

        # Get post links
        post_links = await page.locator('a[href*="/p/"]').all()
        
        for post_link in post_links[:5]:  # Limit to 5 recent posts
            try:
                post_url = await post_link.get_attribute("href")
                if not post_url:
                    continue

                post_id = post_url.split("/p/")[1].rstrip("/")

                # Check if post already exists
                existing_post = db.query(Post).filter(
                    Post.instagram_post_id == post_id
                ).first()

                if not existing_post:
                    existing_post = Post(
                        instagram_post_id=post_id,
                        account_id=account_id,
                        post_url=f"https://www.instagram.com{post_url}"
                    )
                    db.add(existing_post)
                    db.commit()
                    db.refresh(existing_post)

                # Navigate to post
                await page.goto(f"https://www.instagram.com{post_url}")
                await page.wait_for_load_state("networkidle")

                # Scroll comments section to load all
                comments_section = await page.locator('ul[aria-label*="comment"]').first
                if comments_section:
                    for _ in range(10):  # Scroll to load more comments
                        await comments_section.evaluate("el => el.scrollBy(0, el.scrollHeight)")
                        await asyncio.sleep(0.5)

                # Extract comments
                comment_elements = await page.locator(
                    'span[dir="auto"]'
                ).all()

                for comment_elem in comment_elements:
                    try:
                        comment_text = await comment_elem.text_content()
                        if comment_text and len(comment_text) > 0:
                            # Get author (simplified - in production, parse author name)
                            author = "unknown"

                            # Check if comment already exists
                            existing_comment = db.query(Comment).filter(
                                Comment.post_id == existing_post.id,
                                Comment.content == comment_text
                            ).first()

                            if not existing_comment:
                                new_comment = Comment(
                                    post_id=existing_post.id,
                                    author=author,
                                    content=comment_text
                                )
                                db.add(new_comment)
                                db.commit()
                                db.refresh(new_comment)
                                
                                try:
                                    from backend.services.collector_service import get_collector_service
                                    collector = get_collector_service()
                                    await collector.process_comment(db, new_comment, user_id, username)
                                except Exception as err:
                                    logger.error(f"Error calling collector in post comment scrape: {err}")

                    except Exception as e:
                        logger.debug(f"Error parsing comment: {str(e)}")

                db.commit()

            except Exception as e:
                logger.error(f"Error scraping post: {str(e)}")

    except Exception as e:
        logger.error(f"Error in scrape_post_comments: {str(e)}")


async def _scrape_messages(
    page,
    account_id: int,
    username: str,
    user_id: int,
    db: Session
) -> None:
    """
    Navigate to Instagram DMs and collect new messages.
    Stores in Message/Conversation tables.
    """
    try:
        # Navigate to DMs
        await page.goto("https://www.instagram.com/direct/inbox/")
        await page.wait_for_load_state("networkidle")

        # Get conversation list
        conversation_items = await page.locator(
            'a[href^="/direct/t/"]'
        ).all()

        for conversation_item in conversation_items[:10]:  # Limit to 10 recent
            try:
                conversation_url = await conversation_item.get_attribute("href")
                conversation_id_str = conversation_url.split("/direct/t/")[1].rstrip("/")

                # Extract participant name from UI
                participant_name = await conversation_item.locator(
                    'div[role="button"]'
                ).first.text_content()

                # Check if conversation exists
                conversation = db.query(Conversation).filter(
                    Conversation.participant == participant_name
                ).first()

                if not conversation:
                    conversation = Conversation(
                        participant=participant_name
                    )
                    db.add(conversation)
                    db.commit()
                    db.refresh(conversation)

                # Open conversation
                await page.goto(f"https://www.instagram.com/direct/t/{conversation_id_str}/")
                await page.wait_for_load_state("networkidle")

                # Scroll to load messages
                for _ in range(5):
                    await page.evaluate("window.scrollBy(0, -document.body.scrollHeight)")
                    await asyncio.sleep(0.3)

                # Extract messages
                message_elements = await page.locator(
                    'span[class*="message"]'
                ).all()

                for msg_elem in message_elements:
                    try:
                        msg_text = await msg_elem.text_content()
                        if msg_text:
                            existing_msg = db.query(Message).filter(
                                Message.conversation_id == conversation.id,
                                Message.content == msg_text
                            ).first()

                            if not existing_msg:
                                # Simplified: assume alternating sender/receiver
                                is_outgoing = await msg_elem.locator(
                                    '..'
                                ).evaluate("el => el.classList.contains('outgoing')")

                                sender = username if is_outgoing else participant_name
                                receiver = participant_name if is_outgoing else username

                                new_msg = Message(
                                    conversation_id=conversation.id,
                                    sender=sender,
                                    receiver=receiver,
                                    content=msg_text
                                )
                                db.add(new_msg)
                                db.commit()
                                db.refresh(new_msg)

                                try:
                                    from backend.services.collector_service import get_collector_service
                                    collector = get_collector_service()
                                    await collector.process_message(db, new_msg, user_id, username)
                                except Exception as err:
                                    logger.error(f"Error calling collector in message scrape: {err}")

                    except Exception as e:
                        logger.debug(f"Error parsing message: {str(e)}")

                db.commit()

            except Exception as e:
                logger.error(f"Error scraping conversation: {str(e)}")

    except Exception as e:
        logger.error(f"Error in scrape_messages: {str(e)}")


def stop_scraping(account_id: int) -> None:
    """Stop scraper for given account_id"""
    if account_id in _scrapers:
        _scrapers[account_id]["running"] = False


def get_scraper_status(account_id: int) -> Optional[dict]:
    """Get scraper status"""
    return _scrapers.get(account_id)
