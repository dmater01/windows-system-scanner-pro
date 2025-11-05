How to Engage the Scrum Master
1. Start a New, Clean Chat Session
This is a critical step in the BMAD Method. Always start a new chat when switching between the Scrum Master, Developer, and QA agents. This ensures the agent has a clean context and is focused only on the current task, which leads to much better results.

2. Load the Scrum Master Agent
In the new chat window in your IDE, load the sm agent. The command for this depends on your specific IDE:

Claude Code or Windsurf: Type /sm

Cursor or Trae: Type @sm

3. Give the *create Command
Once the agent is loaded, simply give it the command to create the next story from the plan:

*create

What Happens Next
When you give the *create command, the Scrum Master agent will:

Read the sharded documents in your docs/prd/ and docs/architecture/ folders to understand the project plan.

Identify the next story to be implemented from the plan (in this case, the first story for the "Core Infrastructure" phase, MON-001).

Create a new, detailed story file in your docs/stories/ folder.

Populate this file with the user story, acceptance criteria, relevant technical notes from the architecture, and a checklist of subtasks for the developer.

Set the story's initial status to "Draft".

Your role is then to review this drafted story file. If it looks correct and is ready for development, you simply change its status from "Draft" to "Approved". This approval is the signal that the story is ready to be handed off to the dev agent for implementation.