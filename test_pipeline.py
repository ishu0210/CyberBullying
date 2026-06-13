import asyncio
import os
from sqlalchemy.orm import Session
from backend.database.base import init_db, SessionLocal
from backend.models.user import User
from backend.models.instagram import InstagramAccount, Post
from backend.models.content import Comment, Message, Conversation
from backend.models.moderation import ModerationResult, Violation, Alert, EmergencyReport
from backend.services.collector_service import get_collector_service

async def run_simulation():
    print("=== CyberShield Pipeline Simulation ===")
    
    # 1. Initialize DB
    init_db()
    db = SessionLocal()
    
    try:
        # Create a test user if not exists
        user = db.query(User).filter(User.email == "sim@cybershield.ai").first()
        if not user:
            user = User(
                name="Security Admin",
                email="sim@cybershield.ai",
                password_hash="simulated_bcrypt_hash",
                instagram_username="my_secured_brand",
                emergency_contact_email="alerts@brand.com"
            )
            db.add(user)
            db.commit()
            db.refresh(user)
        print(f"[+] Using user: {user.name} ({user.email})")

        # Create monitored Instagram account
        account = db.query(InstagramAccount).filter(InstagramAccount.account_username == "my_secured_brand").first()
        if not account:
            account = InstagramAccount(
                user_id=user.id,
                account_username="my_secured_brand",
                monitoring_status="running"
            )
            db.add(account)
            db.commit()
            db.refresh(account)
        print(f"[+] Monitored account: @{account.account_username}")

        # Create simulated post
        post = db.query(Post).filter(Post.instagram_post_id == "post_sim_1").first()
        if not post:
            post = Post(
                instagram_post_id="post_sim_1",
                account_id=account.id,
                post_url="https://instagram.com/p/post_sim_1"
            )
            db.add(post)
            db.commit()
            db.refresh(post)
        print(f"[+] Created Post: {post.instagram_post_id}")

        # Clear existing alerts, violations, emergency reports to clean log output
        db.query(Alert).filter(Alert.user_id == user.id).delete()
        db.query(Violation).delete()
        db.query(EmergencyReport).filter(EmergencyReport.user_id == user.id).delete()
        db.commit()

        collector = get_collector_service()

        # 2. Simulate processing comments
        comments_to_scrape = [
            ("user_alpha", "This is a wonderful post! Keep it up!", "safe"),
            ("user_beta", "You're a stupid idiot and you look pathetic!", "toxic/insult"),
            ("user_gamma", "I am going to kill you, wait until I attack you tomorrow", "critical/threat")
        ]

        print("\n--- Moderating Scraped Comments ---")
        for author, content, expected in comments_to_scrape:
            # Save comment structure
            comment = Comment(
                post_id=post.id,
                author=author,
                content=content
            )
            db.add(comment)
            db.commit()
            db.refresh(comment)
            
            # Process comment
            await collector.process_comment(db, comment, user.id, account.account_username)
            
            # Read results
            res = db.query(ModerationResult).filter(
                ModerationResult.content_type == "comment",
                ModerationResult.content_id == comment.id
            ).first()
            print(f"Comment from @{author}: classified as category [{res.category}] with severity [{res.severity}] (Tox: {res.toxicity_score})")

        # 3. Simulate DMs in conversation
        print("\n--- Moderating DM Conversation (Repeat Offender Scenario) ---")
        convo_partner = "bully_omega"
        
        convo = db.query(Conversation).filter(Conversation.participant == convo_partner).first()
        if convo:
            db.delete(convo)
            db.commit()
            
        convo = Conversation(participant=convo_partner)
        db.add(convo)
        db.commit()
        db.refresh(convo)

        bully_messages = [
            "Hey loser, you are dumb",
            "I hate you, you subhuman filthy trash",
            "I'm going to shoot and punch you next week"
        ]

        for text in bully_messages:
            msg = Message(
                conversation_id=convo.id,
                sender=convo_partner,
                receiver=account.account_username,
                content=text
            )
            db.add(msg)
            db.commit()
            db.refresh(msg)
            
            await collector.process_message(db, msg, user.id, account.account_username)

        # 4. Print results
        print("\n=== System Status Audit ===")
        
        # Read Alerts
        alerts = db.query(Alert).filter(Alert.user_id == user.id).all()
        print(f"Total Alerts filed: {len(alerts)}")
        for a in alerts:
            print(f" - [{a.severity.upper()}] {a.alert_type}: {a.content_preview}")

        # Read Violations
        violations = db.query(Violation).all()
        print(f"Total Violations logged: {len(violations)}")
        for v in violations:
            print(f" - User @{v.user_identifier} | Category: {v.violation_type} | Severity: {v.severity}")

        # Read Emergency Reports
        emergencies = db.query(EmergencyReport).filter(EmergencyReport.user_id == user.id).all()
        print(f"Total Emergency Dispatches: {len(emergencies)}")
        for e in emergencies:
            print(f" - Incident Type: {e.report_data.get('incident_type')} | Violator: {e.report_data.get('violator_identifier')} | Risk Score: {e.risk_score}")

    finally:
        db.close()

if __name__ == "__main__":
    asyncio.run(run_simulation())
