"""Flask web UI, served on localhost and opened in the phone's browser."""
import subprocess
import threading
import uuid
from pathlib import Path

from flask import Flask, abort, jsonify, redirect, render_template, request, send_file

from .config import Config, save_config
from .chat import chat_reply
from .llm import FREELLMAPI_MODELS, PROVIDERS, get_llm
from .pipeline import ConsentError, run_pipeline

AGENTS = ["writer", "director", "voice", "qa", "mixer"]


def create_app(cfg: Config, testing: bool = False, llm_factory=None) -> Flask:
    app = Flask(__name__)
    app.config["TESTING"] = testing
    app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024  # voice samples are small
    data_dir = Path(cfg.data_dir)
    jobs: dict[str, dict] = {}
    cfg_path = data_dir / "config.json"

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.post("/generate")
    def generate():
        if request.form.get("consent") != "on":
            return jsonify(error="Please confirm the voice sample is yours or you have permission to use it."), 400
        script = request.form.get("script", "")
        if not script.strip():
            return jsonify(error="Please enter a script."), 400
        up = request.files.get("sample")
        if not up or not up.filename:
            return jsonify(error="Please add a voice sample."), 400
        job_id = uuid.uuid4().hex[:12]
        job_dir = data_dir / "jobs" / job_id
        job_dir.mkdir(parents=True, exist_ok=True)
        raw = job_dir / "upload.bin"
        up.save(raw)
        ref = job_dir / "sample.wav"
        r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw), "-ac", "1", "-ar", "24000", str(ref)],
                           capture_output=True)
        if r.returncode != 0:
            return jsonify(error="Could not read that audio file."), 400
        job = {"agents": {a: "waiting" for a in AGENTS}, "finished": False, "error": "", "out": {}, "notes": []}
        jobs[job_id] = job

        def progress(agent, status):
            job["agents"][agent] = status

        def work():
            try:
                job["out"] = run_pipeline(script, ref, True, cfg, progress, job_dir)
            except (ConsentError, ValueError, Exception) as e:  # surfaced to the page
                job["error"] = str(e)
            finally:
                job["finished"] = True

        threading.Thread(target=work, daemon=True).start()
        return jsonify(job_id=job_id)

    @app.get("/status/<job_id>")
    def status(job_id):
        job = jobs.get(job_id) or abort(404)
        return jsonify(agents=job["agents"], finished=job["finished"], error=job["error"])

    @app.get("/download/<job_id>/<fmt>")
    def download(job_id, fmt):
        job = jobs.get(job_id) or abort(404)
        if fmt not in ("wav", "mp3") or fmt not in job["out"]:
            abort(404)
        return send_file(job["out"][fmt], as_attachment=True, download_name=f"voiceover.{fmt}")

    @app.post("/chat")
    def chat():
        body = request.get_json(silent=True) or {}
        message = str(body.get("message", "")).strip()
        if not message:
            return jsonify(error="Empty message"), 400
        llm = None
        try:
            llm = (llm_factory or (lambda: get_llm(cfg)))()
            r = chat_reply(body.get("history") or [], message, llm)
            return jsonify(text=r.text, action=r.action)
        except Exception as e:
            return jsonify(text=f"The chat model isn't available right now ({e}). Check Settings or run setup.sh.",
                           action=None)
        finally:
            if llm is not None and hasattr(llm, "close"):
                llm.close()

    @app.route("/settings", methods=["GET", "POST"])
    def settings():
        if request.method == "POST":
            f = request.form
            cfg.engine = f.get("engine", cfg.engine)
            cfg.remote_url = f.get("remote_url", "").strip()
            cfg.cloud_enabled = f.get("cloud_enabled") == "on"
            cfg.cloud_provider = f.get("cloud_provider", "")
            cfg.cloud_base_url = f.get("cloud_base_url", "").strip()
            cfg.cloud_model = f.get("cloud_model", "").strip()
            if f.get("cloud_key"):  # empty keeps the saved key
                cfg.cloud_key = f["cloud_key"].strip()
            data_dir.mkdir(parents=True, exist_ok=True)
            save_config(cfg, cfg_path)
            return redirect("/settings")
        return render_template("settings.html", cfg=cfg, providers=list(PROVIDERS), models=FREELLMAPI_MODELS,
                               has_key=bool(cfg.cloud_key))

    return app


def main() -> None:  # python -m vostudio.app
    from .config import load_config
    path = Path(Config().data_dir) / "config.json"
    cfg = load_config(path)
    create_app(cfg).run(host="127.0.0.1", port=8080)


if __name__ == "__main__":
    main()
