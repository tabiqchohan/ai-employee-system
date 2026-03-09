"""
Automatic CEO Briefing System for Platinum Tier
Generates daily executive summaries with task status, revenue, and social activity
"""
import os
import json
import time
import threading
import logging
from datetime import datetime, timedelta
from pathlib import Path
import mcp_client


class CEOSummaryGenerator:
    """
    Generates daily CEO briefings with executive summaries
    """
    def __init__(self):
        self.logger = self._setup_logger()
        self.mcp_client = mcp_client.create_cloud_mcp_client()  # Using cloud client to avoid secrets in reports
        self.vault_dir = Path("Vault/CEO_Briefings")
        self.vault_dir.mkdir(parents=True, exist_ok=True)

        # Create directory if it doesn't exist
        Path("Logs").mkdir(exist_ok=True)

    def _setup_logger(self):
        """Setup logging for the CEO briefing system"""
        logger = logging.getLogger("CEO_Briefing")
        logger.setLevel(logging.INFO)
        if not logger.handlers:
            handler = logging.FileHandler("Logs/ceo_briefing.log")
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        return logger

    def collect_daily_metrics(self, date=None):
        """
        Collect daily metrics for the CEO briefing
        """
        if date is None:
            date = datetime.now().date()

        self.logger.info(f"Collecting metrics for {date}")

        # Collect metrics from various sources
        metrics = {
            "date": str(date),
            "summary_timestamp": datetime.now().isoformat(),
            "tasks_completed": self._count_completed_tasks(date),
            "tasks_pending": self._count_pending_tasks(),
            "revenue_activity": self._get_revenue_activity(date),
            "social_activity": self._get_social_activity(date),
            "system_health": self._get_system_health(),
            "alerts": self._get_alerts(date)
        }

        self.logger.info(f"Metrics collected - Completed: {metrics['tasks_completed']}, Pending: {metrics['tasks_pending']}")
        return metrics

    def _count_completed_tasks(self, date):
        """Count tasks completed on a specific date"""
        done_dir = Path("Done")
        if not done_dir.exists():
            return 0

        count = 0
        for task_file in done_dir.glob("*.txt"):
            try:
                # Get file modification time
                file_time = datetime.fromtimestamp(task_file.stat().st_mtime).date()
                if file_time == date:
                    count += 1
            except:
                # Skip files that can't be processed
                continue

        return count

    def _count_pending_tasks(self):
        """Count all pending tasks across all relevant directories"""
        pending_count = 0
        pending_dirs = [
            Path("Needs_Action"),
            Path("In_Progress"),
            Path("Pending_Approval"),
            Path("Approved")
        ]

        for pending_dir in pending_dirs:
            if pending_dir.exists():
                for domain_dir in pending_dir.iterdir():
                    if domain_dir.is_dir():
                        pending_count += len(list(domain_dir.glob("*")))

        return pending_count

    def _get_revenue_activity(self, date):
        """Get revenue/payment related activity"""
        revenue_data = {
            "transactions_count": 0,
            "total_amount": 0,
            "payment_methods": [],
            "revenue_sources": []
        }

        # Look for payment-related tasks in Done directory for the specific date
        done_dir = Path("Done")
        if done_dir.exists():
            for task_file in done_dir.glob("*payment*"):
                try:
                    # Get file modification time
                    file_time = datetime.fromtimestamp(task_file.stat().st_mtime).date()
                    if file_time == date:
                        # Try to extract payment information from the file
                        with open(task_file, 'r', encoding='utf-8') as f:
                            content = f.read()

                        # Look for amount indicators in content
                        import re
                        amounts = re.findall(r'\$(\d+\.?\d*)|(\d+\.?\d*)\s*(USD|EUR|GBP|CAD)', content)
                        for amount_group in amounts:
                            amount_str = amount_group[0] if amount_group[0] else amount_group[1].split()[0] if amount_group[1] else "0"
                            try:
                                amount = float(amount_str)
                                revenue_data["total_amount"] += amount
                                revenue_data["transactions_count"] += 1
                            except ValueError:
                                continue
                except:
                    continue

        return revenue_data

    def _get_social_activity(self, date):
        """Get social media related activity"""
        social_data = {
            "posts_created": 0,
            "engagement_metrics": {},
            "platforms_active": []
        }

        # Look for social-related tasks in Done directory for the specific date
        done_dir = Path("Done")
        if done_dir.exists():
            for task_file in done_dir.glob("*social*"):
                try:
                    # Get file modification time
                    file_time = datetime.fromtimestamp(task_file.stat().st_mtime).date()
                    if file_time == date:
                        social_data["posts_created"] += 1
                        # Extract platform information if available
                        with open(task_file, 'r', encoding='utf-8') as f:
                            content = f.read()
                        if 'linkedin' in content.lower():
                            if 'linkedin' not in social_data["platforms_active"]:
                                social_data["platforms_active"].append('LinkedIn')
                        elif 'twitter' in content.lower():
                            if 'Twitter' not in social_data["platforms_active"]:
                                social_data["platforms_active"].append('Twitter')
                        elif 'facebook' in content.lower():
                            if 'Facebook' not in social_data["platforms_active"]:
                                social_data["platforms_active"].append('Facebook')
                except:
                    continue

        return social_data

    def _get_system_health(self):
        """Get overall system health metrics"""
        health_data = {
            "uptime_hours": 24,  # Placeholder - in real system, this would be actual uptime
            "server_status": "operational",
            "mcp_servers_status": self._check_mcp_servers(),
            "disk_usage_percent": self._get_disk_usage(),
            "recent_errors": self._get_recent_errors()
        }
        return health_data

    def _check_mcp_servers(self):
        """Check status of MCP servers"""
        try:
            # Try to get system health from Audit MCP server
            health_result = self.mcp_client.get_system_health()
            if health_result:
                return health_result.get('result', {}).get('health', {})
        except:
            pass
        return {"status": "unknown"}

    def _get_disk_usage(self):
        """Get disk usage percentage"""
        try:
            import shutil
            total, used, free = shutil.disk_usage("/")
            return round((used / total) * 100, 2)
        except:
            return 0

    def _get_recent_errors(self):
        """Get recent errors from logs"""
        errors = []
        log_dir = Path("Logs")
        if log_dir.exists():
            for log_file in log_dir.glob("*.log"):
                try:
                    with open(log_file, 'r', encoding='utf-8') as f:
                        lines = f.readlines()
                        # Look for recent error lines
                        for line in reversed(lines[-20:]):  # Check last 20 lines
                            if 'ERROR' in line.upper() or 'EXCEPTION' in line.upper():
                                errors.append(line.strip())
                                if len(errors) >= 5:  # Limit to 5 errors
                                    break
                except:
                    continue
        return errors[:5]  # Return max 5 recent errors

    def _get_alerts(self, date):
        """Get any alerts for the day"""
        alerts = []

        # Check if there are any pending tasks that might be overdue
        pending_count = self._count_pending_tasks()
        if pending_count > 50:  # Arbitrary threshold
            alerts.append(f"High number of pending tasks: {pending_count}")

        # Check revenue activity
        revenue_data = self._get_revenue_activity(date)
        if revenue_data["transactions_count"] == 0:
            alerts.append("No revenue transactions recorded for today")

        # Check system health
        health_data = self._get_system_health()
        if health_data["disk_usage_percent"] > 90:
            alerts.append(f"High disk usage: {health_data['disk_usage_percent']}%")

        return alerts

    def generate_briefing(self, date=None):
        """
        Generate the CEO briefing report
        """
        if date is None:
            date = datetime.now().date()

        self.logger.info(f"Generating CEO briefing for {date}")

        # Collect metrics
        metrics = self.collect_daily_metrics(date)

        # Create briefing content
        briefing = {
            "executive_summary": self._create_executive_summary(metrics),
            "detailed_metrics": metrics,
            "recommendations": self._generate_recommendations(metrics),
            "generated_at": datetime.now().isoformat(),
            "report_date": str(date)
        }

        self.logger.info(f"CEO briefing generated for {date}")
        return briefing

    def _create_executive_summary(self, metrics):
        """Create the executive summary section"""
        exec_summary = f"""
PLATINUM TIER CEO BRIEFING - {metrics['date']}

EXECUTIVE SUMMARY
• Tasks Completed Today: {metrics['tasks_completed']}
• Tasks Currently Pending: {metrics['tasks_pending']}
• Revenue Activity: ${metrics['revenue_activity']['total_amount']:.2f} across {metrics['revenue_activity']['transactions_count']} transactions
• Social Activity: {metrics['social_activity']['posts_created']} posts created on {', '.join(metrics['social_activity']['platforms_active']) or 'No platforms'}

SYSTEM HEALTH
• Overall Status: {metrics['system_health']['server_status']}
• Disk Usage: {metrics['system_health']['disk_usage_percent']}%
• MCP Servers: {metrics['system_health']['mcp_servers_status']['status'] if isinstance(metrics['system_health']['mcp_servers_status'], dict) else 'operational'}

ALERTS
"""
        if metrics['alerts']:
            for alert in metrics['alerts']:
                exec_summary += f"• {alert}\n"
        else:
            exec_summary += "• No alerts today\n"

        return exec_summary.strip()

    def _generate_recommendations(self, metrics):
        """Generate recommendations based on metrics"""
        recommendations = []

        # Task backlog recommendation
        if metrics['tasks_pending'] > 30:
            recommendations.append("Consider increasing processing capacity due to high task backlog")

        # Revenue recommendation
        if metrics['revenue_activity']['transactions_count'] == 0:
            recommendations.append("Investigate zero revenue transactions for the day")

        # System health recommendation
        if metrics['system_health']['disk_usage_percent'] > 85:
            recommendations.append("Clean up system logs and temporary files - disk usage is high")

        # Default recommendation if none apply
        if not recommendations:
            recommendations.append("System operating within normal parameters")

        return recommendations

    def save_briefing(self, briefing):
        """
        Save the briefing to the Obsidian Vault directory
        """
        date_str = briefing['report_date']
        filename = f"CEO_Briefing_{date_str.replace('-', '')}.md"
        # Save in Obsidian_Vault/CEO_Briefings/
        obsidian_ceo_dir = Path("Obsidian_Vault/CEO_Briefings")
        obsidian_ceo_dir.mkdir(parents=True, exist_ok=True)
        filepath = obsidian_ceo_dir / filename

        content = f"""# PLATINUM TIER CEO BRIEFING
**Date:** {briefing['report_date']}

---

## Executive Summary

{briefing['executive_summary']}

---

## Metrics

### Task Status
- **Tasks Completed Today:** {briefing['detailed_metrics']['tasks_completed']}
- **Tasks Pending:** {briefing['detailed_metrics']['tasks_pending']}

### Revenue Activity
- **Total Amount:** ${briefing['detailed_metrics']['revenue_activity']['total_amount']:.2f}
- **Transactions:** {briefing['detailed_metrics']['revenue_activity']['transactions_count']}
- **Payment Methods:** {', '.join(briefing['detailed_metrics']['revenue_activity']['payment_methods']) or 'N/A'}

### Social Activity
- **Posts Created:** {briefing['detailed_metrics']['social_activity']['posts_created']}
- **Active Platforms:** {', '.join(briefing['detailed_metrics']['social_activity']['platforms_active']) or 'None'}

### System Health
- **Status:** {briefing['detailed_metrics']['system_health']['server_status']}
- **Disk Usage:** {briefing['detailed_metrics']['system_health']['disk_usage_percent']}%
- **Recent Errors:** {len(briefing['detailed_metrics']['system_health']['recent_errors'])}

---

## Risk Areas

"""

        # Add risk areas based on alerts and system health
        for alert in briefing['detailed_metrics']['alerts']:
            content += f"- ⚠️ {alert}\n"

        if not briefing['detailed_metrics']['alerts']:
            content += "- No significant risks identified today\n"

        content += f"\n## Opportunities\n"

        # Add opportunities based on positive metrics or trends
        if briefing['detailed_metrics']['tasks_completed'] > 10:  # Example threshold
            content += f"- High task throughput indicates operational efficiency\n"
        if briefing['detailed_metrics']['revenue_activity']['transactions_count'] > 0:
            content += f"- Revenue generation activity present\n"
        if briefing['detailed_metrics']['social_activity']['posts_created'] > 0:
            content += f"- Active social engagement\n"

        if briefing['recommendations']:
            content += f"- Recommendations from system: {', '.join(briefing['recommendations'])}\n"
        else:
            content += f"- No specific opportunities identified today\n"

        content += f"\n---\n\n## References\n\n"

        # Add internal links to related tasks
        try:
            # Look for task-related files in the Done directory for the day
            done_dir = Path("Done")
            if done_dir.exists():
                task_files = []
                for task_file in done_dir.glob("*.txt"):
                    try:
                        # Get file modification time
                        file_time = datetime.fromtimestamp(task_file.stat().st_mtime).date()
                        if str(file_time) == date_str:
                            task_name = task_file.stem
                            # Create link to the corresponding task note if it exists
                            obsidian_tasks_dir = Path("Obsidian_Vault/Tasks")
                            if obsidian_tasks_dir.exists():
                                # Find the corresponding task note
                                for note_file in obsidian_tasks_dir.glob(f"{task_name}*.md"):
                                    task_note_name = note_file.stem
                                    content += f"- Related Task: [[{task_note_name}]]\n"
                                    break  # Link to first matching task
                    except:
                        continue  # Skip files that can't be processed

            # Add link to the corresponding daily note
            daily_note_filename = f"{date_str}.md"
            daily_note_path = Path("Obsidian_Vault/Daily_Notes") / daily_note_filename
            if daily_note_path.exists():
                content += f"- Daily Note: [[{date_str}]]\n"

        except Exception as e:
            self.logger.warning(f"Error adding internal links to briefing: {e}")

        content += f"""

## RECOMMENDATIONS

"""
        for rec in briefing['recommendations']:
            content += f"- {rec}\n"

        content += f"""

---
*Generated automatically by Platinum Tier AI System*
*Timestamp: {briefing['generated_at']}*
"""

        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)

        self.logger.info(f"CEO briefing saved to {filepath}")
        return filepath

    def generate_and_save_daily_briefing(self, date=None):
        """
        Generate and save the daily CEO briefing
        """
        try:
            briefing = self.generate_briefing(date)
            filepath = self.save_briefing(briefing)
            return filepath
        except Exception as e:
            self.logger.error(f"Error generating CEO briefing: {e}")
            return None


class CEOBriefingScheduler:
    """
    Scheduler for automatic CEO briefings
    """
    def __init__(self):
        self.generator = CEOSummaryGenerator()
        self.is_running = False
        self.thread = None
        self.logger = self.generator.logger

    def start_scheduler(self):
        """Start the daily briefing scheduler"""
        if not self.is_running:
            self.is_running = True
            self.thread = threading.Thread(target=self._run_scheduler, daemon=True)
            self.thread.start()
            self.logger.info("CEO Briefing Scheduler started")

    def stop_scheduler(self):
        """Stop the daily briefing scheduler"""
        if self.is_running:
            self.is_running = False
            if self.thread:
                self.thread.join(timeout=5)
            self.logger.info("CEO Briefing Scheduler stopped")

    def _run_scheduler(self):
        """Main scheduler loop"""
        self.logger.info("CEO Briefing Scheduler running...")

        # Generate a briefing immediately for today
        today = datetime.now().date()
        self.logger.info(f"Generating initial briefing for {today}")
        self.generator.generate_and_save_daily_briefing(today)

        while self.is_running:
            # Check if it's time to generate a new briefing (daily at 6 PM)
            now = datetime.now()
            target_time = now.replace(hour=18, minute=0, second=0, microsecond=0)  # 6 PM

            # If we've passed 6 PM today, target next day
            if now.time() >= target_time.time():
                target_time = target_time + timedelta(days=1)

            # Calculate seconds until next briefing time
            seconds_until = (target_time - now).total_seconds()

            self.logger.info(f"Next CEO briefing scheduled for {target_time.strftime('%Y-%m-%d %H:%M:%S')}")

            # Sleep until the next briefing time (or until shutdown)
            while seconds_until > 0 and self.is_running:
                # Sleep in 60-second increments to check for shutdown
                sleep_time = min(60, seconds_until)
                time.sleep(sleep_time)

                # Recalculate remaining time (in case system clock changed)
                now = datetime.now()
                seconds_until = (target_time - now).total_seconds()

            # Generate briefing if still running
            if self.is_running:
                today = datetime.now().date()
                self.logger.info(f"Generating daily briefing for {today}")
                self.generator.generate_and_save_daily_briefing(today)

    def generate_immediate_briefing(self, date=None):
        """Generate a briefing immediately (not scheduled)"""
        return self.generator.generate_and_save_daily_briefing(date)


# Global instance for easy access
ceo_briefing_scheduler = CEOBriefingScheduler()


def start_ceo_briefing_scheduler():
    """Start the CEO briefing scheduler"""
    global ceo_briefing_scheduler
    ceo_briefing_scheduler.start_scheduler()


def generate_ceo_briefing_now(date=None):
    """Generate a CEO briefing immediately"""
    global ceo_briefing_scheduler
    return ceo_briefing_scheduler.generate_immediate_briefing(date)


if __name__ == "__main__":
    print("Platinum Tier CEO Briefing System")
    print("Starting scheduler...")

    # For testing, generate a briefing immediately
    scheduler = CEOBriefingScheduler()

    # Generate a test briefing for today
    print(f"Generating test briefing for {datetime.now().date()}")
    result = scheduler.generate_immediate_briefing()
    if result:
        print(f"Briefing generated successfully: {result}")
    else:
        print("Failed to generate briefing")

    # Start the scheduler
    scheduler.start_scheduler()
    print("Scheduler started. Press Ctrl+C to stop.")

    try:
        # Keep running
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nStopping scheduler...")
        scheduler.stop_scheduler()
        print("Scheduler stopped.")