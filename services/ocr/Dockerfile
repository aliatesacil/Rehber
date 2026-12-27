FROM python:3.13-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-tur tesseract-ocr-eng espeak-ng ffmpeg && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --uid 10001 --no-create-home app \
    && mkdir -p /models /state && chown 10001:10001 /models /state
# Natural Turkish voice (Piper). Same version and voice as the bench (.tools/agent-e2e, .tools/piper-voices);
# the voice is checked against the SHA-256 of the copy the WER measurements used (11 Dec 2026).
ARG PIPER_VOICE_BASE=https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/tr/tr_TR/dfki/medium
RUN pip install --no-cache-dir piper-tts==1.9.0 && mkdir -p /voices \
    && python -c "import urllib.request as u; [u.urlretrieve('${PIPER_VOICE_BASE}/' + n, '/voices/' + n) for n in ('tr_TR-dfki-medium.onnx', 'tr_TR-dfki-medium.onnx.json')]" \
    && printf '%s  %s\n' \
       2844717f524ab965d3fe86e60562cbb601d3e456836efcc2196cc3a14112a8fb /voices/tr_TR-dfki-medium.onnx \
       13ebd7810f1b61b5027583cf3131a0a233b6ea81c38f2200ebc4ff41c3cca039 /voices/tr_TR-dfki-medium.onnx.json \
       | sha256sum -c -
# Third reader of a dose/date/price line (line_reader.py): the image carries only the code. onnxruntime and numpy come
# with piper-tts and faster-whisper; the model file is mounted read-only (REHBER_LINE_MODEL, README "Üçüncü okuyucu").
ENV REHBER_TTS_ENGINE=piper REHBER_PIPER_MODEL=/voices/tr_TR-dfki-medium.onnx
COPY alarms.py shop_order.py shop_page.js browser_drive.py ./
COPY app.py label_values.py line_reader.py scene.py agent.py dialogue.py reminders.py glass.py stt.py sos.py qr.py gs1.py product_db.py local_vlm.py memory.py state_store.py metrics.py setup_qr.py tr_speech.py tts.py live_look.py menu.py second_look.py cut_frame.py asked.py firmware_update.py token_guard.py walk_words.py walk_path.py walk_maps.py walk_route.py service.py panel_guide.py bridge_settings.py assistant_tools.py tr_dates.py tr_facts.py desk_control.py desk_task.py manage.py web_lookup.py ./
COPY connectors/ ./connectors/
USER 10001
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)"]
# 8 threads: OCR 1 + 1 waiting (REHBER_BUSY_WAIT_S), agent 1, glass 1, fast checks 2, live look 1 can all be
# busy and /v1/sos, which never takes a slot, still finds a free thread.
CMD ["gunicorn", "service:create_app()", "--bind", "0.0.0.0:8000", "--workers", "1", "--threads", "8", "--keep-alive", "15", "--timeout", "60", "--graceful-timeout", "5", "--limit-request-line", "2048", "--limit-request-field_size", "16384"]
