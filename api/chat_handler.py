from agents.task_classification_agent import TaskClassificationAgent
from agents.appointment_agent import AppointmentAgent
from agents.consultant_agent import ConsultantAgent
import uuid

global_session_id = str(uuid.uuid4())

task_agent = TaskClassificationAgent(
    AppointmentAgent(session_id=global_session_id), 
    ConsultantAgent(session_id=global_session_id)
)

async def ProcessUserInput_stream(user_input, state=None, context=None, username=None):
    if context is None:
        context = {}

    if username:
        context['user_id'] = username

    async for token in task_agent.classify_task_stream(user_input, context=context):
        yield token