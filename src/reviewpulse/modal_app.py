# Run once:  modal run src/reviewpulse/modal_app.py
# Deploy:    modal deploy src/reviewpulse/modal_app.py
# Stop:      modal app stop reviewpulse   (takes both public URLs offline; deploy again to restart)
import modal

app = modal.App("reviewpulse")

image = (
    modal.Image.debian_slim(python_version="3.11")
    .uv_sync()  # same package versions as uv.lock
    .add_local_python_source("reviewpulse")
)

secret = modal.Secret.from_name("app-keys")


@app.function(image=image, secrets=[secret], timeout=300)
def analyse_review(review: str) -> dict:
    # Imported here so it loads inside the container, after the secret is set
    from langfuse import get_client

    from reviewpulse.pipeline import pipeline

    ticket = pipeline.invoke({"review": review})
    get_client().flush()  # send traces before the container stops
    return ticket


# The REST API from api.py
@app.function(image=image, secrets=[secret], timeout=300, max_containers=2)
@modal.concurrent(max_inputs=20)
@modal.asgi_app(requires_proxy_auth=True)  # callers must send a Modal proxy auth token
def api():
    from reviewpulse.api import api as web_api

    return web_api


# The web page from ui.py
# One container only: Gradio keeps each visitor's session in memory
@app.function(image=image, secrets=[secret], timeout=300, max_containers=1)
@modal.concurrent(max_inputs=20)
@modal.asgi_app()
def ui():
    import gradio as gr
    from fastapi import FastAPI

    from reviewpulse.ui import build_ui

    return gr.mount_gradio_app(FastAPI(), build_ui(), path="")


@app.local_entrypoint()
def main(review: str = "My order arrived broken and nobody answers my emails."):
    for key, value in analyse_review.remote(review).items():
        print(f"{key:18}: {value}")
