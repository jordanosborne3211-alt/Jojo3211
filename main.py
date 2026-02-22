from fastapi import FastAPI, File, UploadFile
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import json
import os
import requests
from fastapi.responses import HTMLResponse

try:
    import litellm  # Minimalistic LLM library (you can replace with huggingface, etc.)
except Exception:
    litellm = None

app = FastAPI()


class InferenceRequest(BaseModel):
    prompt: str
    max_tokens: int = 512


def call_ollama(prompt: str, max_tokens: int, model: str):
    """Call local Ollama HTTP API at http://localhost:11434/api/generate.

    Ollama returns newline-delimited JSON; parse each line and combine responses.
    """
    url = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434/api/generate")
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,  # Get full response at once, not streaming
    }
    resp = requests.post(url, json=payload, timeout=120)
    resp.raise_for_status()
    
    # Ollama returns newline-delimited JSON
    response_text = ""
    for line in resp.text.strip().split("\n"):
        if line.strip():
            try:
                data = json.loads(line)
                if isinstance(data, dict):
                    response_text += data.get("response", "")
            except json.JSONDecodeError:
                pass
    
    return response_text if response_text else str(resp.json())


@app.post("/v1/inference")
async def inference(request: InferenceRequest):
    """
    Inference endpoint.

    If `OLLAMA_MODEL` env var is set, the server will try to call Ollama local API.
    Otherwise it falls back to `litellm` if available.
    """
    model = os.environ.get("OLLAMA_MODEL")
    if model:
        try:
            text = call_ollama(request.prompt, request.max_tokens, model)
            return JSONResponse(content={"model": model, "response": text})
        except Exception as e:
            return JSONResponse(status_code=500, content={"error": str(e)})

    if litellm is None:
        return JSONResponse(status_code=500, content={"error": "No backend available (set OLLAMA_MODEL or install litellm)"})

    response = litellm.completion(
        model="deepseek/deepseek-r1-distill-7b",
        messages=[{"role": "user", "content": request.prompt}],
        max_tokens=request.max_tokens,
    )
    return JSONResponse(content=response)


@app.get("/chat")
async def chat_page():
        html = """
        <!doctype html>
        <html>
            <head>
                <meta charset="utf-8" />
                <title>DeepSeek Chat</title>
                <style>
                    body { font-family: Arial, sans-serif; margin: 2rem; }
                    #chat { border:1px solid #ccc; padding:1rem; height:300px; overflow:auto; }
                    #prompt { width:100%; box-sizing:border-box; }
                </style>
            </head>
            <body>
                <h3>DeepSeek Chat</h3>
                <div id="chat"></div>
                <textarea id="prompt" rows="3" placeholder="Type your message..."></textarea>
                <div style="margin-top:.5rem;"><button id="send">Send</button></div>

                <script>
                const chat = document.getElementById('chat');
                const promptEl = document.getElementById('prompt');
                const send = document.getElementById('send');

                function append(role, text){
                    const el = document.createElement('div');
                    el.innerHTML = `<strong>${role}:</strong> ${text}`;
                    chat.appendChild(el);
                    chat.scrollTop = chat.scrollHeight;
                }

                send.onclick = async ()=>{
                    const p = promptEl.value.trim();
                    if(!p) return;
                    append('You', p);
                    promptEl.value = '';
                    append('Bot','...');
                    try{
                        const res = await fetch('/v1/inference',{
                            method:'POST', headers:{'Content-Type':'application/json'},
                            body: JSON.stringify({prompt: p, max_tokens: 256})
                        });
                        const data = await res.json();
                        // remove the last '...' placeholder
                        chat.lastChild.remove();
                        const text = data.response || data.output || JSON.stringify(data);
                        append('Bot', text);
                    }catch(e){
                        chat.lastChild.remove();
                        append('Bot', 'Error: '+e.message);
                    }
                };
                </script>
            </body>
        </html>
        """
        return HTMLResponse(content=html, status_code=200)
