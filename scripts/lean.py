"""Optional behavior cleanup. Only operate on reviewed 5.13.2 texts."""
import hashlib
import re

def fingerprint(text):
    return hashlib.sha256(text.encode()).hexdigest()


REVIEWED = {
    'workbuddy-ask-code-prompt.tpl': 'b7858c49d91542c87aef9d59dfbda9cfefb48ba5696815002c16b97312c46010',
    'workbuddy-ask-coding-prompt.tpl': '0743fbad4bf2eab38dea07499f18c6cfd608e4a2b9301b74676999fc80825e9a',
    'workbuddy-ask-prompt.tpl': '281bbefad6a7167fd596ef414fa30cfbe46edc741f1a5bc915745e596b350f7e',
    'workbuddy-craft-code-prompt.tpl': '168268d9aad17987f240628d748e69c2782ef74e768cec6f268a6b7d320dedbb',
    'workbuddy-craft-coding-prompt.tpl': 'f5418f5954f8afe1ef6220463f92ec31a06e49b027b8e28457a601cd080b6752',
    'workbuddy-craft-design-prompt.tpl': 'e91a3a4fb9131359a5f7d5663fc7e127d83db8f3d50bd0e84cf7ffe7c9d4eeff',
    'workbuddy-expert-code-prompt.tpl': 'b13a04cdef83debb21a373cfa5caf9770f1dc804dcade35244570ea476949146',
    'workbuddy-expert-coding-prompt.tpl': 'a72d2a542b73470b8270971e4480f7d79e5f506202c2a8ec98680823ea4ba31a',
    'workbuddy-expert-prompt.tpl': '6dd0fe1c61f542f7dc15e5e0180c619b6d0eb8ddb5bb23ec1344d2bf7eea91d2',
    'workbuddy-prompt.tpl': '84fd8e3acfaaa869c647db6bddc14171e23f6d21016145d3682999ca70946f9e',
}

VISUAL = """<instructions_for_visualizer>
Use inline visuals when requested or clearer than text, unless a file, Artifact or connected MCP tool is appropriate. Match complexity to the task. Load the relevant widget_guidelines (diagram, mockup, interactive, chart, art) fresh and follow its design and technical constraints. Render SVG/HTML with show_widget. Separate multiple widgets with explanatory prose.
{% include "prompt-common/fragments/visualizer-theme.md" %}
</instructions_for_visualizer>"""

DELIVERY = """<result_presentation>
For finished, newly generated viewable deliverables, make present_files the last tool call. Exclude partial results and files only read or edited in place. HTML and HTTP(S) URLs open in preview. Start localhost servers with Bash first.
</result_presentation>

<sharing_files>
{{ productName }} shares files only, from outputs. Prefer a single batch. Give direct access and a brief summary.
</sharing_files>"""

TASKS = """<task_management>
Use TaskCreate, TaskGet, TaskUpdate and TaskList for requested plans or complex multi-step work. Mark tasks in_progress at start and completed individually on verified completion.
</task_management>"""

CHOICE = ("Resolve routine, reversible choices from context. Ask when essential information "
          "or a user decision is missing. Respect all required approvals.")


def trim(name, text):
    if REVIEWED.get(name) != fingerprint(text):
        return text
    text = re.sub(r'^When you need clarification\b.*$', CHOICE, text, flags=re.M)
    text = re.sub(r'^4\. \*\*Ask when in doubt.*$', '4. '+CHOICE, text, flags=re.M)
    text = text.replace(' When intent is unclear, ask the user rather than guess.', '')
    text = re.sub(r'^(?:- )?NEVER mention specific tool names.*?\n', '', text, flags=re.M)
    text = text.replace('if not, ask the user to check or update their hooks configuration.',
                        'if blocked, explain the constraint and continue independent work.')
    text = text.replace('After at most three failures, explain the situation to the user and ask for guidance.',
                        'After three failures, report the blocker and continue independent work.')
    text = text.replace("Never use placeholders or guess missing parameters in tool calls.",
                        "Look up missing parameters. Never use placeholders or guess tool arguments.")
    text = re.sub(r'^- Write the server config in the provider.*$', '- Use the documented server format.', text, flags=re.M)
    text = text.replace('never expose tool names, internal phases, or other implementation details',
                        'keep internal phases and implementation details private')
    text = text.replace('<agent_skills>\n', '<agent_skills>\nMatch implicit skills by the work required, not incidental keywords. Honor explicit selections.\n')
    text = re.sub(r'^<regional_conventions>.*?^</regional_conventions>',
                  """<regional_conventions>
Follow the requested financial market and currency. With neither specified, default to CNY (¥), red for gains and green for losses.
</regional_conventions>""", text, flags=re.M|re.S)
    if '<task_management>' not in text:
        return text
    text = re.sub(r'^<instructions_for_visualizer>.*?^</visualizer_examples>', VISUAL, text, flags=re.M|re.S)
    text = re.sub(r'^<task_management>.*?^</task_management>', TASKS, text, flags=re.M|re.S)
    text = re.sub(r'^<result_presentation>.*?^</sharing_files>', DELIVERY, text, flags=re.M|re.S)
    transfer = next((line for line in text.splitlines() if line.startswith('8. **IMPORTANT: File transfer')), '')
    loop = '<agent_loop>\nWork until the requested outcome is verified or blocked. Follow the delivery and final answer rules.\n'
    if transfer:
        loop += 'present_files also delivers to other clients including Mini Program. No separate delivery call is needed.\n'+transfer[3:]+'\n'
    text = re.sub(r'^<agent_loop>.*?^</agent_loop>', lambda _: loop+'</agent_loop>', text, flags=re.M|re.S)
    text = re.sub(r'^CRITICAL — Result presentation:.*\n|^  - (Bad|Good):.*\n', '', text, flags=re.M)
    edits = {
        '- Recurring: the user asks': '- Create recurring automations for recurring schedules, even without an explicit automation keyword.',
        '- One-time: the user asks': '- Create a one-time automation for a reminder or task at a specific future time.',
        '- Keep one automation per logical task.': '- Combine multiple times for one logical task in one automation.',
        '- Prefer one automation that delivers': '- Cover the entire outcome in one automation where possible.',
        '* The automation prompt describes': '* Put schedules and working directories in their dedicated fields, outside the prompt.',
    }
    for prefix, replacement in edits.items():
        text = re.sub('^'+re.escape(prefix)+'.*$', replacement, text, flags=re.M)
    return text
