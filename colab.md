# Run the remote voice server on free Google Colab

1. Open colab.research.google.com, create a notebook, set Runtime > Change runtime type > GPU (T4).
2. Cell 1: `!pip install chatterbox-tts flask pyngrok`
3. Cell 2: upload `server.py` (Files panel), then `!python server.py --host 0.0.0.0 --port 5000 &`
4. Cell 3: expose it with a tunnel of your choice (for example ngrok with your own free token) and paste the https URL into Settings > Remote server URL.

Colab free limits can end sessions without warning. Use it for quality renders, not long unattended jobs.
