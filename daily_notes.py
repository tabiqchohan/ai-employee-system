"""
Daily Notes System for Obsidian Vault
Automatically generates daily notes with task metrics, payments, social actions, and system health
"""
import os
import json
from datetime import datetime, date
from pathlib import Path
import logging
from ceo_briefing import CEOSummaryGenerator

class DailyNotesGenerator:
    """Generates daily notes for Obsidian Vault"""

    def __init__(self):
        self.logger = self._setup_logger()
        self.vault_daily_notes_dir = Path("Obsidian_Vault/Daily_Notes")
        self.vault_daily_notes_dir.mkdir(parents=True, exist_ok=True)

        # Initialize CEO summary generator to reuse metrics collection
        self.ceo_generator = CEOSummaryGenerator()

    def _setup_logger(self):
        """Setup logging for daily notes system"""
        logger = logging.getLogger("DailyNotes")
        logger.setLevel(logging.INFO)
        if not logger.handlers:
            handler = logging.FileHandler("Logs/daily_notes.log")
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        return logger

    def generate_daily_note(self, target_date=None):
        """Generate daily note for a specific date (defaults to today)"""
        if target_date is None:
            target_date = date.today()

        self.logger.info(f"Generating daily note for {target_date}")

        # Collect metrics for the target date
        metrics = self._collect_daily_metrics(target_date)

        # Create the daily note content
        note_content = self._create_daily_note_content(target_date, metrics)

        # Write to file
        note_filename = f"{target_date}.md"
        note_path = self.vault_daily_notes_dir / note_filename

        with open(note_path, 'w', encoding='utf-8') as f:
            f.write(note_content)

        self.logger.info(f"Daily note created: {note_path}")
        return note_path

    def _collect_daily_metrics(self, target_date):
        """Collect daily metrics using CEO summary generator"""
        # Use the CEO summary generator's methods to collect metrics
        metrics = {
            "date": str(target_date),
            "tasks_processed": self._count_tasks_processed(target_date),
            "tasks_completed": self._count_completed_tasks(target_date),
            "revenue_activity": self._get_revenue_activity(target_date),
            "social_activity": self._get_social_activity(target_date),
            "system_health": self._get_system_health(),
            "alerts": self._get_alerts(target_date),
            "summary_timestamp": datetime.now().isoformat()
        }
        return metrics

    def _count_tasks_processed(self, target_date):
        """Count tasks processed (moved to In_Progress) on specific date"""
        processed_count = 0
        in_progress_dirs = [
            Path("In_Progress/cloud"),
            Path("In_Progress/local")
        ]

        for in_progress_dir in in_progress_dirs:
            if in_progress_dir.exists():
                for task_file in in_progress_dir.glob("*"):
                    try:
                        # Get file modification time
                        file_time = datetime.fromtimestamp(task_file.stat().st_mtime).date()
                        if file_time == target_date:
                            processed_count += 1
                    except:
                        continue  # Skip files that can't be processed

        return processed_count

    def _count_completed_tasks(self, target_date):
        """Count tasks completed on a specific date (using CEO summary generator method)"""
        try:
            # Use the existing method from CEO summary generator
            count = self.ceo_generator._count_completed_tasks(target_date)
            return count
        except Exception as e:
            self.logger.error(f"Error counting completed tasks: {e}")
            return 0

    def _get_revenue_activity(self, target_date):
        """Get revenue/payment related activity (using CEO summary generator method)"""
        try:
            # Use the existing method from CEO summary generator
            revenue_data = self.ceo_generator._get_revenue_activity(target_date)
            return revenue_data
        except Exception as e:
            self.logger.error(f"Error getting revenue activity: {e}")
            return {"transactions_count": 0, "total_amount": 0, "payment_methods": [], "revenue_sources": []}

    def _get_social_activity(self, target_date):
        """Get social media related activity (using CEO summary generator method)"""
        try:
            # Use the existing method from CEO summary generator
            social_data = self.ceo_generator._get_social_activity(target_date)
            return social_data
        except Exception as e:
            self.logger.error(f"Error getting social activity: {e}")
            return {"posts_created": 0, "engagement_metrics": {}, "platforms_active": []}

    def _get_system_health(self):
        """Get overall system health metrics (using CEO summary generator method)"""
        try:
            # Use the existing method from CEO summary generator
            health_data = self.ceo_generator._get_system_health()
            return health_data
        except Exception as e:
            self.logger.error(f"Error getting system health: {e}")
            return {
                "uptime_hours": 0,
                "server_status": "unknown",
                "disk_usage_percent": 0,
                "recent_errors": []
            }

    def _get_alerts(self, target_date):
        """Get any alerts for the day"""
        alerts = []
        # Check if there are any pending tasks that might be overdue
        pending_count = self.ceo_generator._count_pending_tasks()
        if pending_count > 50:  # Arbitrary threshold
            alerts.append(f"High number of pending tasks: {pending_count}")

        # Check revenue activity
        revenue_data = self._get_revenue_activity(target_date)
        if revenue_data["transactions_count"] == 0:
            alerts.append("No revenue transactions recorded for today")

        # Check system health
        health_data = self._get_system_health()
        if health_data["disk_usage_percent"] > 90:
            alerts.append(f"High disk usage: {health_data['disk_usage_percent']}%")

        return alerts

    def _create_daily_note_content(self, target_date, metrics):
        """Create the markdown content for the daily note"""
        today_str = target_date.strftime("%A, %B %d, %Y")

        content = f"""# {today_str}

## Tasks

### Tasks Processed Today
- **Total Processed:** {metrics['tasks_processed']}

### Tasks Completed Today
- **Total Completed:** {metrics['tasks_completed']}

## Revenue Activity
- **Transactions:** {metrics['revenue_activity']['transactions_count']}
- **Total Amount:** ${metrics['revenue_activity']['total_amount']:.2f}
- **Payment Methods:** {', '.join(metrics['revenue_activity']['payment_methods']) or 'N/A'}
- **Revenue Sources:** {', '.join(metrics['revenue_activity']['revenue_sources']) or 'N/A'}

## Social Activity
- **Posts Created:** {metrics['social_activity']['posts_created']}
- **Active Platforms:** {', '.join(metrics['social_activity']['platforms_active']) or 'None'}

## System Health
- **Server Status:** {metrics['system_health']['server_status']}
- **Disk Usage:** {metrics['system_health']['disk_usage_percent']}%
- **Uptime:** {metrics['system_health']['uptime_hours']} hours
- **Recent Errors:** {len(metrics['system_health']['recent_errors'])}

## Executive Summary
- Tasks processed: {metrics['tasks_processed']}
- Tasks completed: {metrics['tasks_completed']}
- Revenue: ${metrics['revenue_activity']['total_amount']:.2f} across {metrics['revenue_activity']['transactions_count']} transactions
- Social activity: {metrics['social_activity']['posts_created']} posts

## Alerts
"""

        if metrics['alerts']:
            for alert in metrics['alerts']:
                content += f"- ⚠️ {alert}\n"
        else:
            content += "- No alerts today\n"

        # Add recent errors if any
        recent_errors = metrics['system_health']['recent_errors']
        if recent_errors:
            content += "\n## Recent Errors\n"
            for error in recent_errors[:5]:  # Limit to first 5 errors
                content += f"- {error}\n"

        content += f"\n---\n*Generated automatically by Platinum Tier AI System*\n*Note generated at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*"

        return content

    def _get_ceo_briefing_for_date(self, target_date):
        """Get CEO briefing for the target date if available"""
        ceo_briefings_dir = Path("Vault/CEO_Briefings")
        if ceo_briefings_dir.exists():
            # Look for the CEO briefing file for this date
            briefing_filename = f"CEO_Briefing_{target_date.strftime('%Y%m%d')}.md"
            briefing_path = ceo_briefings_dir / briefing_filename
            if briefing_path.exists():
                try:
                    with open(briefing_path, 'r', encoding='utf-8') as f:
                        return f.read()
                except Exception as e:
                    self.logger.error(f"Error reading CEO briefing: {e}")
        return None


class DailyNotesScheduler:
    """Scheduler for automatic daily note generation"""

    def __init__(self):
        self.generator = DailyNotesGenerator()
        self.is_running = False
        self.logger = self.generator.logger
        self.current_thread = None

    def start_scheduler(self):
        """Start the daily note scheduler in a background thread"""
        import threading
        self.is_running = True

        def scheduler_loop():
            from datetime import datetime, timedelta
            import time

            self.logger.info("Daily Notes Scheduler started")

            while self.is_running:
                try:
                    now = datetime.now()
                    # Schedule for next day at 11:59 PM (just before midnight)
                    next_run = now.replace(hour=23, minute=59, second=0, microsecond=0)

                    # If we've passed today's scheduled time, target tomorrow
                    if now.time() >= next_run.time():
                        next_run += timedelta(days=1)

                    # Calculate seconds until next run
                    seconds_until = (next_run - now).total_seconds()

                    self.logger.info(f"Next daily note scheduled for {next_run.strftime('%Y-%m-%d %H:%M:%S')}")

                    # Sleep until the next run (or until shutdown)
                    while seconds_until > 0 and self.is_running:
                        sleep_time = min(60, seconds_until)  # Check every minute
                        time.sleep(sleep_time)

                        # Recalculate remaining time
                        now = datetime.now()
                        seconds_until = (next_run - now).total_seconds()

                    # Generate daily note if still running
                    if self.is_running:
                        # Generate note for today (not tomorrow)
                        target_date = now.date()
                        self.logger.info(f"Generating daily note for {target_date}")

                        try:
                            self.generator.generate_daily_note(target_date)
                        except Exception as e:
                            self.logger.error(f"Error generating daily note: {e}")

                except Exception as e:
                    self.logger.error(f"Error in daily notes scheduler: {e}")
                    time.sleep(60)  # Wait a minute before retrying

        self.current_thread = threading.Thread(target=scheduler_loop, daemon=True)
        self.current_thread.start()
        self.logger.info("Daily Notes Scheduler thread started")

    def stop_scheduler(self):
        """Stop the daily note scheduler"""
        if self.is_running:
            self.is_running = False
            if self.current_thread:
                self.current_thread.join(timeout=5)
            self.logger.info("Daily Notes Scheduler stopped")

    def generate_daily_note_now(self, target_date=None):
        """Generate a daily note immediately (not scheduled)"""
        return self.generator.generate_daily_note(target_date)


# Global instance for easy access
daily_notes_scheduler = DailyNotesScheduler()


def start_daily_notes_scheduler():
    """Start the daily notes scheduler"""
    global daily_notes_scheduler
    daily_notes_scheduler.start_scheduler()


def generate_daily_note_now(target_date=None):
    """Generate a daily note immediately"""
    global daily_notes_scheduler
    return daily_notes_scheduler.generate_daily_note_now(target_date)


if __name__ == "__main__":
    print("Platinum Tier Daily Notes System")
    print("Generating today's daily note...")

    # For testing, generate a note immediately
    generator = DailyNotesGenerator()
    result = generator.generate_daily_note()

    if result:
        print(f"Daily note generated successfully: {result}")
    else:
        print("Failed to generate daily note")

    # You can also start the scheduler to run continuously
    print("Starting scheduler...")
    scheduler = DailyNotesScheduler()
    scheduler.start_scheduler()
    print("Scheduler started. Press Ctrl+C to stop.")

    try:
        # Keep running
        while True:
            import time
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nStopping scheduler...")
        scheduler.stop_scheduler()
        print("Scheduler stopped.")