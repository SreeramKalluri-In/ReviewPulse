# A simple web page for trying the app
#   uv run python -m reviewpulse.ui
import gradio as gr

from reviewpulse.pipeline import pipeline


def build_ui():
    # Called when you press Submit. Returns one value for each output box
    def check_review(review):
        if not review.strip():
            raise gr.Error("Please type a review first")
        ticket = pipeline.invoke(
            {"review": review},
            config={"metadata": {"langfuse_tags": ["gradio"]}},
        )
        reply = ticket.pop("reply")  # show the reply in its own box
        return ticket, reply

    demo = gr.Interface(
        fn=check_review,
        inputs=gr.Textbox(label="Customer review", lines=4, max_length=5000),
        outputs=[gr.JSON(label="Support ticket"), gr.Textbox(label="Reply", lines=8)],
        title="ReviewPulse",
        examples=[
            ["The cooler is really fantastic and gives good air flow."],
            ["Product is good but packaging is bad."],
            ["Sparks came out of the iron and my daughter was right next to it."],
        ],
        cache_examples=False,  # do not call Gemini for the examples at startup
        flagging_mode="never",
    )
    return demo


def main():
    build_ui().launch(share = True)  # opens on http://127.0.0.1:7860


if __name__ == "__main__":
    main()
