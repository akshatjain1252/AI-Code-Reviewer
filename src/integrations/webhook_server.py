"""
Webhook Server for AI PR Reviewer.
Handles GitHub webhook events for automated PR reviews.
"""

import hmac
import hashlib
from typing import Optional
from datetime import datetime
import json

from flask import Flask, request, jsonify

from src.config.settings import get_settings
from src.utils.logger import get_logger, setup_logger
from src.graph.state import create_initial_state, ReviewState
from src.graph.workflow import create_review_workflow, run_review_sync
from src.models.review import ReviewType

logger = get_logger(__name__)


def create_webhook_app() -> Flask:
    """
    Create and configure the Flask webhook application.
    
    Returns:
        Configured Flask app
    """
    app = Flask(__name__)
    settings = get_settings()
    
    # Initialize logging
    setup_logger(level=settings.log_level)
    
    # Store active reviews (in production, use Redis or similar)
    app.reviews = {}
    
    @app.route("/health", methods=["GET"])
    def health_check():
        """Health check endpoint."""
        return jsonify({
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat(),
            "version": "1.0.0",
        })
    
    @app.route("/webhook", methods=["POST"])
    def handle_webhook():
        """Handle GitHub webhook events."""
        
        # Verify signature
        if settings.github_webhook_secret:
            signature = request.headers.get("X-Hub-Signature-256", "")
            if not _verify_signature(request.data, signature, settings.github_webhook_secret):
                logger.warning("Invalid webhook signature")
                return jsonify({"error": "Invalid signature"}), 401
        
        # Get event type
        event_type = request.headers.get("X-GitHub-Event", "")
        delivery_id = request.headers.get("X-GitHub-Delivery", "")
        
        logger.info(
            "Received webhook",
            event_type=event_type,
            delivery_id=delivery_id
        )
        
        # Parse payload
        try:
            payload = request.get_json()
        except Exception as e:
            logger.error("Failed to parse webhook payload", error=str(e))
            return jsonify({"error": "Invalid payload"}), 400
        
        # Handle different events
        if event_type == "pull_request":
            return _handle_pull_request(payload, delivery_id, app)
        elif event_type == "pull_request_review":
            return _handle_review_event(payload)
        elif event_type == "ping":
            return jsonify({"message": "pong"})
        else:
            logger.debug("Ignoring event", event_type=event_type)
            return jsonify({"message": f"Event {event_type} ignored"})
    
    @app.route("/review", methods=["POST"])
    def manual_review():
        """
        Trigger a manual review.
        
        Expected payload:
        {
            "repo": "owner/repo",
            "pr_number": 123,
            "github_token": "optional_token"
        }
        """
        try:
            data = request.get_json()
        except Exception:
            return jsonify({"error": "Invalid JSON"}), 400
        
        repo = data.get("repo")
        pr_number = data.get("pr_number")
        token = data.get("github_token") or settings.github_token
        
        if not repo or not pr_number:
            return jsonify({"error": "Missing repo or pr_number"}), 400
        
        # Create review state
        state = create_initial_state(
            review_type=ReviewType.PULL_REQUEST,
            repo_url=f"https://github.com/{repo}",
            pr_number=pr_number,
            github_token=token,
        )
        
        # Run review (synchronously for now)
        try:
            result = run_review_sync(state)
            
            return jsonify({
                "review_id": result.review_id,
                "status": result.status.value,
                "score": result.scores.overall_score if result.scores else None,
                "issues_count": len(result.all_issues),
            })
        except Exception as e:
            logger.error("Manual review failed", error=str(e))
            return jsonify({"error": str(e)}), 500
    
    @app.route("/reviews/<review_id>", methods=["GET"])
    def get_review(review_id: str):
        """Get review status and results."""
        
        if review_id in app.reviews:
            review = app.reviews[review_id]
            return jsonify({
                "review_id": review_id,
                "status": review.get("status"),
                "result": review.get("result"),
            })
        
        return jsonify({"error": "Review not found"}), 404
    
    return app


def _verify_signature(payload: bytes, signature: str, secret: str) -> bool:
    """Verify GitHub webhook signature."""
    
    if not signature.startswith("sha256="):
        return False
    
    expected = "sha256=" + hmac.new(
        secret.encode(),
        payload,
        hashlib.sha256
    ).hexdigest()
    
    return hmac.compare_digest(signature, expected)


def _handle_pull_request(payload: dict, delivery_id: str, app: Flask) -> tuple:
    """Handle pull_request webhook event."""
    
    settings = get_settings()
    action = payload.get("action", "")
    
    # Only handle opened, synchronize (new commits), and reopened
    if action not in ["opened", "synchronize", "reopened"]:
        logger.debug("Ignoring PR action", action=action)
        return jsonify({"message": f"Action {action} ignored"}), 200
    
    pr = payload.get("pull_request", {})
    repo = payload.get("repository", {})
    
    pr_number = pr.get("number")
    repo_name = repo.get("full_name")
    
    if not pr_number or not repo_name:
        return jsonify({"error": "Missing PR or repo info"}), 400
    
    logger.info(
        "Processing PR",
        repo=repo_name,
        pr=pr_number,
        action=action
    )
    
    # Check if we should review this PR
    labels = [l.get("name", "") for l in pr.get("labels", [])]
    if "skip-review" in labels:
        logger.info("Skipping review due to label")
        return jsonify({"message": "Review skipped due to label"}), 200
    
    # Check minimum lines changed
    additions = pr.get("additions", 0)
    deletions = pr.get("deletions", 0)
    total_changes = additions + deletions
    
    if total_changes < settings.min_lines_for_review:
        logger.info(
            "Skipping review - too few changes",
            changes=total_changes
        )
        return jsonify({"message": "Review skipped - too few changes"}), 200
    
    # Create review state
    state = create_initial_state(
        review_type=ReviewType.PULL_REQUEST,
        repo_url=repo.get("clone_url"),
        pr_number=pr_number,
        github_token=settings.github_token,
        config={
            "delivery_id": delivery_id,
            "action": action,
            "head_branch": pr.get("head", {}).get("ref"),
        }
    )
    
    # Store review tracking
    app.reviews[state.review_id] = {
        "status": "pending",
        "pr": pr_number,
        "repo": repo_name,
    }
    
    # Run review
    # In production, this should be async (e.g., using Celery)
    try:
        result = run_review_sync(state)
        
        app.reviews[state.review_id]["status"] = result.status.value
        app.reviews[state.review_id]["result"] = {
            "score": result.scores.overall_score if result.scores else None,
            "issues": len(result.all_issues),
            "grade": result.scores.grade if result.scores else None,
        }
        
        logger.info(
            "Review completed",
            review_id=state.review_id,
            score=result.scores.overall_score if result.scores else None
        )
        
        return jsonify({
            "message": "Review completed",
            "review_id": state.review_id,
            "score": result.scores.overall_score if result.scores else None,
        })
        
    except Exception as e:
        logger.error("Review failed", error=str(e))
        app.reviews[state.review_id]["status"] = "failed"
        app.reviews[state.review_id]["error"] = str(e)
        
        return jsonify({
            "error": "Review failed",
            "review_id": state.review_id,
        }), 500


def _handle_review_event(payload: dict) -> tuple:
    """Handle pull_request_review webhook event."""
    
    # Could be used to track review responses
    action = payload.get("action", "")
    logger.debug("Review event", action=action)
    
    return jsonify({"message": "Review event received"}), 200


def run_server(host: str = "0.0.0.0", port: int = 5000, debug: bool = False):
    """
    Run the webhook server.
    
    Args:
        host: Host to bind to
        port: Port to listen on
        debug: Enable debug mode
    """
    app = create_webhook_app()
    
    logger.info(
        "Starting webhook server",
        host=host,
        port=port,
        debug=debug
    )
    
    app.run(host=host, port=port, debug=debug)


if __name__ == "__main__":
    settings = get_settings()
    run_server(
        host=settings.webhook_host,
        port=settings.webhook_port,
        debug=settings.debug_mode,
    )
