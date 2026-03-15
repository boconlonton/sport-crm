import uuid

import gradio as gr

from client import post_chat

USER_ID = "gradio-user"


with gr.Blocks(title="Court Booking Agent") as demo:
    gr.Markdown("# Court Booking Agent")
    gr.Markdown("Chat with the agent to book a court. Start a new conversation to reset.")

    thread_id_state = gr.State(value=lambda: str(uuid.uuid4()))

    chatbot = gr.Chatbot(height=500)
    msg_input = gr.Textbox(
        placeholder="e.g. Book 2 courts tomorrow from 2pm to 4pm",
        label="Message",
        autofocus=True,
    )

    with gr.Row():
        submit_btn = gr.Button("Send", variant="primary")
        new_btn = gr.Button("New Conversation")

    def handle_submit(message: str, history: list, thread_id: str):
        if not message.strip():
            return history, "", thread_id
        try:
            reply = post_chat(message, USER_ID, thread_id)
        except Exception as e:
            reply = f"Error: {e}"
        history = history + [
            {"role": "user", "content": message},
            {"role": "assistant", "content": reply},
        ]
        return history, "", thread_id

    submit_btn.click(
        handle_submit,
        inputs=[msg_input, chatbot, thread_id_state],
        outputs=[chatbot, msg_input, thread_id_state],
    )
    msg_input.submit(
        handle_submit,
        inputs=[msg_input, chatbot, thread_id_state],
        outputs=[chatbot, msg_input, thread_id_state],
    )

    def handle_new_conversation():
        return [], "", str(uuid.uuid4())

    new_btn.click(
        handle_new_conversation,
        outputs=[chatbot, msg_input, thread_id_state],
    )


if __name__ == "__main__":
    demo.launch()
