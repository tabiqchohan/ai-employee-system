"""
Advanced Reasoning Loop for Platinum Tier
Implements multi-step task planning and complex decision chains
"""
import json
import time
import logging
from datetime import datetime
from pathlib import Path
import mcp_client


class ReasoningEngine:
    """
    Advanced reasoning engine that implements multi-step planning and decision making
    """
    def __init__(self, config_file="reasoning_config.json"):
        self.config = self._load_config(config_file)
        self.logger = self._setup_logger()
        self.mcp_client = mcp_client.create_cloud_mcp_client()
        self.task_history = []

    def _load_config(self, config_file):
        """Load configuration for the reasoning engine"""
        default_config = {
            "enabled": True,
            "max_complexity_for_reasoning": "high",
            "logging_level": "INFO",
            "max_retries": 3
        }

        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                file_config = json.load(f)
                default_config.update(file_config)
        except FileNotFoundError:
            # Create default config file if it doesn't exist
            with open(config_file, 'w', encoding='utf-8') as f:
                json.dump(default_config, f, indent=2)
        except json.JSONDecodeError:
            pass  # Use defaults if config file is malformed

        return default_config

    def _setup_logger(self):
        """Setup logging for the reasoning engine"""
        logger = logging.getLogger("ReasoningEngine")
        # Set log level based on config
        level_str = self.config.get("logging_level", "INFO")
        level = getattr(logging, level_str.upper(), logging.INFO)
        logger.setLevel(level)
        if not logger.handlers:
            handler = logging.FileHandler("Logs/reasoning_loop.log")
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        return logger

    def analyze_task(self, task_content):
        """
        Analyze a task and break it down into multiple steps
        """
        self.logger.info(f"Analyzing task: {task_content[:100]}...")

        # Basic analysis based on task content
        analysis = {
            "original_content": task_content,
            "task_type": self._identify_task_type(task_content),
            "complexity": self._calculate_complexity(task_content),
            "required_steps": self._plan_steps(task_content),
            "dependencies": [],
            "estimated_duration": None,
            "success_criteria": self._define_success_criteria(task_content),
            "timestamp": datetime.now().isoformat()
        }

        self.logger.info(f"Task analysis completed. Type: {analysis['task_type']}, Complexity: {analysis['complexity']}")
        return analysis

    def _identify_task_type(self, task_content):
        """Identify the type of task from content"""
        content_lower = task_content.lower()

        if any(keyword in content_lower for keyword in ['email', 'send', 'message', '@']):
            return 'email'
        elif any(keyword in content_lower for keyword in ['social', 'post', 'tweet', 'linkedin', 'facebook', 'twitter', 'instagram']):
            return 'social'
        elif any(keyword in content_lower for keyword in ['accounting', 'invoice', 'payment', 'transaction', 'book']):
            return 'accounting'
        elif any(keyword in content_lower for keyword in ['whatsapp', 'message', 'chat', 'text']):
            return 'whatsapp'
        elif any(keyword in content_lower for keyword in ['payment', 'transfer', 'pay', 'money']):
            return 'payment'
        elif any(keyword in content_lower for keyword in ['plan', 'schedule', 'organize', 'arrange']):
            return 'planning'
        else:
            return 'general'

    def _calculate_complexity(self, task_content):
        """Calculate complexity of the task"""
        # Simple complexity calculation based on content length and keywords
        complexity_score = len(task_content) / 100  # Base on content length

        # Add complexity for certain keywords
        complex_keywords = ['and', 'with', 'including', 'as well as', 'also', 'but', 'except']
        for keyword in complex_keywords:
            if keyword in task_content.lower():
                complexity_score += 0.5

        if complexity_score < 1:
            return 'low'
        elif complexity_score < 2:
            return 'medium'
        else:
            return 'high'

    def _plan_steps(self, task_content):
        """Plan the required steps for the task"""
        task_type = self._identify_task_type(task_content)

        steps = []

        if task_type == 'email':
            steps = [
                {"id": 1, "action": "draft_email", "description": "Create email draft", "depends_on": []},
                {"id": 2, "action": "validate_recipient", "description": "Validate recipient address", "depends_on": [1]},
                {"id": 3, "action": "check_content", "description": "Review content quality", "depends_on": [1]},
                {"id": 4, "action": "schedule_approval", "description": "Schedule for approval", "depends_on": [2, 3]}
            ]
        elif task_type == 'social':
            steps = [
                {"id": 1, "action": "draft_post", "description": "Create social media draft", "depends_on": []},
                {"id": 2, "action": "check_hashtags", "description": "Validate hashtags", "depends_on": [1]},
                {"id": 3, "action": "optimize_content", "description": "Optimize content for platform", "depends_on": [1]},
                {"id": 4, "action": "schedule_approval", "description": "Schedule for approval", "depends_on": [2, 3]}
            ]
        elif task_type == 'accounting':
            steps = [
                {"id": 1, "action": "validate_amount", "description": "Validate transaction amount", "depends_on": []},
                {"id": 2, "action": "check_account", "description": "Verify account details", "depends_on": [1]},
                {"id": 3, "action": "draft_entry", "description": "Create accounting entry draft", "depends_on": [1, 2]},
                {"id": 4, "action": "schedule_approval", "description": "Schedule for approval", "depends_on": [3]}
            ]
        else:
            # General steps for other task types
            steps = [
                {"id": 1, "action": "analyze_request", "description": "Analyze request details", "depends_on": []},
                {"id": 2, "action": "plan_execution", "description": "Plan execution steps", "depends_on": [1]},
                {"id": 3, "action": "prepare_draft", "description": "Prepare draft", "depends_on": [2]},
                {"id": 4, "action": "schedule_approval", "description": "Schedule for approval", "depends_on": [3]}
            ]

        return steps

    def _define_success_criteria(self, task_content):
        """Define success criteria for the task"""
        task_type = self._identify_task_type(task_content)

        base_criteria = {
            "execution_status": "completed",
            "quality_check": "passed",
            "timeliness": "on_time"
        }

        if task_type in ['email', 'social', 'whatsapp']:
            base_criteria["delivery_status"] = "delivered"
        elif task_type in ['accounting', 'payment']:
            base_criteria["financial_accuracy"] = "verified"

        return base_criteria

    def generate_plan(self, analysis):
        """
        Generate a detailed plan based on analysis
        """
        self.logger.info(f"Generating plan for task: {analysis['task_type']}")

        plan = {
            "task_id": f"plan_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            "analysis": analysis,
            "plan": {
                "steps": analysis["required_steps"],
                "dependencies": analysis["dependencies"],
                "complexity": analysis["complexity"],
                "task_type": analysis["task_type"],
                "created_at": datetime.now().isoformat()
            },
            "execution_strategy": self._determine_strategy(analysis),
            "fallback_options": self._generate_fallbacks(analysis)
        }

        # Send to Planning MCP server
        self._send_to_planning_mcp(plan)

        self.logger.info(f"Plan generated and sent to Planning MCP: {plan['task_id']}")
        return plan

    def _determine_strategy(self, analysis):
        """Determine execution strategy based on task analysis"""
        strategy = {
            "approach": "standard",
            "resource_allocation": "default",
            "risk_level": self._assess_risk(analysis),
            "estimated_effort": self._estimate_effort(analysis)
        }

        return strategy

    def _assess_risk(self, analysis):
        """Assess risk level of the task"""
        if analysis['complexity'] == 'high':
            return 'medium'
        else:
            return 'low'

    def _estimate_effort(self, analysis):
        """Estimate effort required for the task"""
        complexity = analysis['complexity']
        if complexity == 'low':
            return 'minimal'
        elif complexity == 'medium':
            return 'moderate'
        else:
            return 'significant'

    def _generate_fallbacks(self, analysis):
        """Generate fallback options for the task"""
        fallbacks = []

        if analysis['task_type'] in ['email', 'social']:
            fallbacks.append({
                "id": 1,
                "description": "Use alternative channel if primary fails",
                "condition": "primary_channel_unavailable"
            })

        fallbacks.append({
            "id": 2,
            "description": "Escalate to human if automated processing fails",
            "condition": "automated_processing_failure"
        })

        return fallbacks

    def _send_to_planning_mcp(self, plan):
        """Send the plan to the Planning MCP server"""
        try:
            task_id = plan['task_id']
            task_type = plan['analysis']['task_type']
            description = f"Advanced plan for {task_type} task"
            priority = "high" if plan['analysis']['complexity'] == 'high' else "medium"

            result = self.mcp_client.create_task_plan(
                task_id=task_id,
                task_type=task_type,
                domain=task_type,
                description=description,
                priority=priority
            )

            if result:
                self.logger.info(f"Plan sent to Planning MCP: {task_id}")
            else:
                self.logger.warning(f"Failed to send plan to Planning MCP: {task_id}")

        except Exception as e:
            self.logger.error(f"Error sending plan to Planning MCP: {e}")

    def execute_reasoning_loop(self, task_content):
        """
        Execute the complete reasoning loop for a task
        """
        # Check if reasoning is enabled in config
        if not self.config.get("enabled", True):
            self.logger.info("Reasoning loop disabled by configuration")
            return None

        self.logger.info(f"Starting reasoning loop for task")

        # Step 1: Analyze the task
        analysis = self._analyze_with_retry(task_content, max_retries=self.config.get("max_retries", 3))
        if not analysis:
            self.logger.error("Task analysis failed after retries")
            return None

        # Step 2: Generate plan
        plan = self.generate_plan(analysis)

        # Step 3: Validate plan
        is_valid = self._validate_plan(plan)
        if not is_valid:
            self.logger.warning("Plan validation failed, attempting to refine")
            plan = self._refine_plan(plan)

        # Step 4: Execute or return for further processing
        self.task_history.append({
            "plan_id": plan['task_id'],
            "created_at": datetime.now().isoformat(),
            "status": "completed"
        })

        self.logger.info(f"Reasoning loop completed for task: {plan['task_id']}")
        return plan

    def _analyze_with_retry(self, task_content, max_retries=3):
        """Analyze task with retry logic"""
        for attempt in range(max_retries):
            try:
                return self.analyze_task(task_content)
            except Exception as e:
                self.logger.warning(f"Task analysis failed on attempt {attempt + 1}: {e}")
                if attempt == max_retries - 1:
                    return None
                time.sleep(1)  # Wait before retry

    def _validate_plan(self, plan):
        """Validate the generated plan"""
        # Check if plan has required elements
        required_fields = ['task_id', 'analysis', 'plan', 'execution_strategy']

        for field in required_fields:
            if field not in plan:
                self.logger.warning(f"Plan validation failed: missing {field}")
                return False

        # Check if steps are properly defined
        if not plan['plan'].get('steps'):
            self.logger.warning("Plan validation failed: no steps defined")
            return False

        return True

    def _refine_plan(self, plan):
        """Refine the plan if validation fails"""
        self.logger.info(f"Refining plan: {plan['task_id']}")

        # Add any missing elements
        if 'fallback_options' not in plan:
            plan['fallback_options'] = self._generate_fallbacks(plan['analysis'])

        if 'execution_strategy' not in plan:
            plan['execution_strategy'] = self._determine_strategy(plan['analysis'])

        self.logger.info(f"Plan refined: {plan['task_id']}")
        return plan


class ReasoningLoop:
    """
    Main reasoning loop that orchestrates the reasoning engine
    """
    def __init__(self, config_file="reasoning_config.json"):
        self.reasoning_engine = ReasoningEngine(config_file)
        self.config_file = config_file
        # Use config setting for active state as well
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)
                self.is_active = config.get("enabled", True)
        except (FileNotFoundError, json.JSONDecodeError):
            self.is_active = True  # Default to True

    def process_task_with_reasoning(self, task_content):
        """
        Process a task through the reasoning loop
        """
        if not self.is_active:
            # If reasoning is disabled, return the original content
            return {"task_content": task_content, "requires_reasoning": False}

        result = self.reasoning_engine.execute_reasoning_loop(task_content)

        if result:
            return {
                "task_content": task_content,
                "requires_reasoning": True,
                "plan": result,
                "enhanced_content": self._enhance_task_content(task_content, result)
            }
        else:
            # If reasoning fails, return original content
            return {"task_content": task_content, "requires_reasoning": False, "fallback": True}

    def _enhance_task_content(self, original_content, plan):
        """Enhance task content with reasoning insights"""
        # For now, return original content; in a more advanced implementation
        # this could enrich the content with insights from the plan
        return original_content

    def toggle_reasoning(self, active):
        """Enable or disable the reasoning loop"""
        self.is_active = active
        status = "enabled" if active else "disabled"
        self.reasoning_engine.logger.info(f"Reasoning loop {status}")


# Global instance for easy access
reasoning_loop = ReasoningLoop("reasoning_config.json")


def process_task_with_reasoning(task_content):
    """
    Process a task through the reasoning loop
    """
    global reasoning_loop
    return reasoning_loop.process_task_with_reasoning(task_content)


def get_reasoning_status():
    """
    Get the current status of the reasoning loop
    """
    global reasoning_loop
    return {"is_active": reasoning_loop.is_active}


def toggle_reasoning(active):
    """
    Enable or disable the reasoning loop
    """
    global reasoning_loop
    reasoning_loop.toggle_reasoning(active)


if __name__ == "__main__":
    # Example usage
    print("Platinum Tier Reasoning Engine")
    print("Initializing reasoning engine...")

    engine = ReasoningEngine()

    # Example task
    example_task = "Send an email to john@example.com about the quarterly report with attachment"
    print(f"\nAnalyzing example task: {example_task}")

    analysis = engine.analyze_task(example_task)
    print(f"Analysis: {json.dumps(analysis, indent=2)}")

    plan = engine.generate_plan(analysis)
    print(f"Generated plan: {json.dumps(plan['plan'], indent=2)}")