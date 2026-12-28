# smoke.py — run: modal run smoke.py
import modal

app = modal.App("reviewpulse-smoke")

@app.function()
def ping(name: str) -> str:
    print(f"Hello from a Modal container, {name}!")
    return f"pong from {name}"

@app.local_entrypoint()
def main():
    print("Laptop says:", ping.local("laptop"))
    print("Cloud says:", ping.remote("cloud"))