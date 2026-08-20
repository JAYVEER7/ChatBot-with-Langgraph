import streamlit as st
from langgraph_backend_chatbot import chatbot
from langchain_core.messages import HumanMessage, AIMessage
import uuid


# ****************************************
# Utility functions
# ****************************************

def generate_thread_id():
    return str(uuid.uuid4())


def create_chat_title(user_input):

    title = user_input.strip()

    # Keep sidebar title short
    if len(title) > 35:
        title = title[:35] + "..."

    return title


def add_thread(thread_id, title="New Chat"):

    if thread_id not in st.session_state['chat_threads']:
        st.session_state['chat_threads'][thread_id] = title


def reset_thread_chat():

    thread_id = generate_thread_id()

    st.session_state['thread_id'] = thread_id

    st.session_state['message_history'] = []

    add_thread(thread_id, "New Chat")


def load_conversation(thread_id):

    state = chatbot.get_state(
        config={
            'configurable': {
                'thread_id': thread_id
            }
        }
    )

    return state.values.get('messages', [])


# ****************************************
# Session Setup
# ****************************************

if 'message_history' not in st.session_state:
    st.session_state['message_history'] = []


if 'thread_id' not in st.session_state:
    st.session_state['thread_id'] = generate_thread_id()


if 'chat_threads' not in st.session_state:
    st.session_state['chat_threads'] = {}


# Add current thread
add_thread(
    st.session_state['thread_id'],
    "New Chat"
)


# ****************************************
# Sidebar UI
# ****************************************

st.sidebar.title('LangGraph Chatbot')


if st.sidebar.button('New Chat'):

    reset_thread_chat()

    st.rerun()


st.sidebar.header('My Conversations')


for thread_id, chat_title in reversed(
    list(st.session_state['chat_threads'].items())
):

    if st.sidebar.button(
        chat_title,
        key=f"thread_{thread_id}"
    ):

        st.session_state['thread_id'] = thread_id

        messages = load_conversation(thread_id)

        temp_messages = []

        for msg in messages:

            if isinstance(msg, HumanMessage):
                role = 'user'
            else:
                role = 'assistant'

            temp_messages.append({
                'role': role,
                'content': msg.content
            })

        st.session_state['message_history'] = temp_messages

        st.rerun()


# ****************************************
# Main UI
# ****************************************

for message in st.session_state['message_history']:

    with st.chat_message(message['role']):
        st.text(message['content'])


user_input = st.chat_input('Type here')


if user_input:

    thread_id = st.session_state['thread_id']


    # ------------------------------------
    # Create title from first message
    # ------------------------------------

    if len(st.session_state['message_history']) == 0:

        title = create_chat_title(user_input)

        st.session_state['chat_threads'][thread_id] = title


    # ------------------------------------
    # Add user message
    # ------------------------------------

    st.session_state['message_history'].append({
        'role': 'user',
        'content': user_input
    })


    with st.chat_message('user'):
        st.text(user_input)


    CONFIG = {
        'configurable': {
            'thread_id': thread_id
        }
    }


    # ------------------------------------
    # Get AI response
    # ------------------------------------

    with st.chat_message("assistant"):

        def ai_only_stream():

            for message_chunk, metadata in chatbot.stream(

                {
                    "messages": [
                        HumanMessage(content=user_input)
                    ]
                },

                config=CONFIG,

                stream_mode="messages"
            ):

                if isinstance(message_chunk, AIMessage):

                    yield message_chunk.content


        ai_message = st.write_stream(
            ai_only_stream()
        )


    # ------------------------------------
    # Save assistant response
    # ------------------------------------

    st.session_state['message_history'].append({
        'role': 'assistant',
        'content': ai_message
    })
