package com.nevermind.voicestudio

import android.app.Activity
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.media.MediaPlayer
import android.media.MediaRecorder
import android.net.Uri
import android.os.Bundle
import android.speech.tts.TextToSpeech
import android.speech.tts.UtteranceProgressListener
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.widget.*
import org.json.JSONObject
import java.io.File
import java.net.HttpURLConnection
import java.net.URL
import java.util.Locale
import kotlin.concurrent.thread

class MainActivity : Activity(), TextToSpeech.OnInitListener {
    private lateinit var tts: TextToSpeech
    private lateinit var script: EditText
    private lateinit var status: TextView
    private lateinit var sampleInfo: TextView
    private lateinit var voicePicker: Spinner
    private lateinit var speed: SeekBar
    private lateinit var pitch: SeekBar
    private lateinit var endpoint: EditText
    private lateinit var model: EditText
    private lateinit var apiKey: EditText
    private lateinit var agentOutput: EditText
    private lateinit var providerPicker: Spinner
    private lateinit var chatInput: EditText
    private lateinit var chatLog: TextView
    private val chatHistory = org.json.JSONArray()
    private val sectionAnchors = linkedMapOf<String, View>()
    private var recorder: MediaRecorder? = null
    private var player: MediaPlayer? = null
    private var sampleUri: Uri? = null
    private var ready = false
    private var latestAudio: File? = null
    private var voices: List<android.speech.tts.Voice> = emptyList()

    private val bg = Color.rgb(12, 15, 25)
    private val panel = Color.rgb(23, 29, 44)
    private val panel2 = Color.rgb(30, 38, 56)
    private val white = Color.rgb(241, 245, 255)
    private val muted = Color.rgb(151, 164, 188)
    private val accent = Color.rgb(119, 103, 255)
    private val teal = Color.rgb(54, 208, 190)

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.statusBarColor = bg
        window.navigationBarColor = Color.BLACK
        tts = TextToSpeech(this, this)
        buildScreen()
    }

    private fun buildScreen() {
        val scroll = ScrollView(this).apply { setBackgroundColor(bg) }
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(20), dp(24), dp(20), dp(30))
            setBackgroundColor(bg)
        }
        scroll.addView(root)
        setContentView(scroll)

        root.addView(actionButton("☰  ALL TOOLS  ·  OPEN SIDEBAR", false) {
            showToolsSidebar(scroll)
        })
        root.addView(TextView(this).apply {
            text = "✦  VOICEOVER STUDIO     •     0.3"
            textSize = 13f
            letterSpacing = .08f
            setTextColor(teal)
            typeface = Typeface.DEFAULT_BOLD
        })
        root.addView(TextView(this).apply {
            text = "Your voice.\nYour story."
            textSize = 31f
            setTextColor(white)
            typeface = Typeface.create("sans-serif", Typeface.BOLD)
            setPadding(0, dp(18), 0, dp(5))
        })
        root.addView(label("Turn a script into narration.", muted, 14f))

        sectionTitle(root, "SCRIPT", "01")
        val editor = card()
        script = EditText(this).apply {
            hint = "Paste or write your narration here..."
            setHintTextColor(Color.rgb(111, 124, 148))
            setTextColor(white)
            textSize = 16f
            minLines = 7
            gravity = Gravity.TOP
            setPadding(dp(12), dp(12), dp(12), dp(12))
            background = null
        }
        editor.addView(script, matchWrap())
        editor.addView(actionButton("Writer · Improve script", false) { runAgent("writer") })
        editor.addView(actionButton("Director · Split into scenes", false) { runAgent("director") })
        root.addView(editor, matchWrap())

        sectionTitle(root, "VOICE SAMPLE", "02")
        val sample = card()
        sampleInfo = label("No voice sample selected", muted, 13f)
        sample.addView(sampleInfo)
        sample.addView(actionButton("Choose audio sample", false) { chooseSample() })
        sample.addView(actionButton("Record voice sample", false) { startRecording() })
        sample.addView(actionButton("Stop recording", false) { stopRecording() })
        root.addView(sample, matchWrap())

        sectionTitle(root, "VOICE CONTROLS", "03")
        val controls = card()
        controls.addView(label("Installed system voice", white, 13f))
        voicePicker = Spinner(this)
        controls.addView(voicePicker, matchWrap())
        controls.addView(label("Speed", muted, 12f))
        speed = SeekBar(this).apply { max = 200; progress = 100 }
        controls.addView(speed)
        controls.addView(label("Pitch", muted, 12f))
        pitch = SeekBar(this).apply { max = 200; progress = 100 }
        controls.addView(pitch)
        controls.addView(label("100% = normal. Available voices depend on Android TTS packs.", muted, 11f))
        root.addView(controls, matchWrap())

        sectionTitle(root, "GENERATE & EXPORT", "04")
        val output = card()
        output.addView(actionButton("▶  Listen to script", false) { speakPreview() })
        output.addView(actionButton("✦  Generate WAV voiceover", true) { generate() })
        output.addView(actionButton("▶  Play generated audio", false) { playGenerated() })
        output.addView(actionButton("↓  Download / Save WAV", false) { saveWav() })
        output.addView(actionButton("↗  Share audio file", false) { shareAudio() })
        output.addView(actionButton("Download MP3 (not available yet)", false) {
            status.text = "●  MP3 encoding is not included yet. WAV export is available; I won't rename WAV data as MP3."
        })
        root.addView(output, matchWrap())

        sectionTitle(root, "OPTIONAL CLOUD BRAIN", "05")
        val cloud = card()
        cloud.addView(label("AI provider", muted, 12f))
        providerPicker = Spinner(this)
        providerPicker.adapter = ArrayAdapter(this, android.R.layout.simple_spinner_dropdown_item,
            listOf("OpenRouter", "Groq", "Google Gemini (OpenAI-compatible)", "Custom OpenAI-compatible"))
        cloud.addView(providerPicker, matchWrap())
        cloud.addView(label("API endpoint", muted, 12f))
        endpoint = field("https://openrouter.ai/api/v1/chat/completions")
        cloud.addView(endpoint, matchWrap())
        cloud.addView(label("Model ID (editable)", muted, 12f))
        model = field("openrouter/free")
        model.setText("openrouter/free")
        cloud.addView(model, matchWrap())
        providerPicker.onItemSelectedListener = object : android.widget.AdapterView.OnItemSelectedListener {
            override fun onNothingSelected(parent: android.widget.AdapterView<*>?) {}
            override fun onItemSelected(parent: android.widget.AdapterView<*>?, view: View?, position: Int, id: Long) {
                when (position) {
                    0 -> { endpoint.setText("https://openrouter.ai/api/v1/chat/completions"); model.setText("openrouter/free") }
                    1 -> { endpoint.setText("https://api.groq.com/openai/v1/chat/completions"); model.setText("llama-3.3-70b-versatile") }
                    2 -> { endpoint.setText("https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"); model.setText("gemini-2.0-flash") }
                    else -> { endpoint.setText(""); model.setText("") }
                }
            }
        }
        cloud.addView(label("API key (kept only in memory for this session)", muted, 12f))
        apiKey = field("Paste provider API key", true)
        cloud.addView(apiKey, matchWrap())
        cloud.addView(label("Only the script and prompt are sent when you tap a cloud agent. Voice samples are never sent by this feature.", muted, 11f))
        root.addView(cloud, matchWrap())

        sectionTitle(root, "AI MODEL CHAT", "06")
        val chatCard = card()
        chatLog = label("Voiceover Studio AI chat is ready. Connect a provider and API key above.", white, 13f)
        chatCard.addView(chatLog, matchWrap())
        chatInput = EditText(this).apply {
            hint = "Ask an AI model anything..."
            setHintTextColor(muted); setTextColor(white); textSize = 14f
            minLines = 2; gravity = Gravity.TOP
            setPadding(dp(10), dp(10), dp(10), dp(10)); background = shape(panel2, 10)
        }
        chatCard.addView(chatInput, matchWrap())
        chatCard.addView(actionButton("Send message to AI", true) { sendChatMessage() })
        chatCard.addView(actionButton("Clear chat", false) {
            while (chatHistory.length() > 0) chatHistory.remove(0)
            chatLog.text = "Chat cleared."
        })
        root.addView(chatCard, matchWrap())

        sectionTitle(root, "AGENT RESULT", "07")
        val resultCard = card()
        agentOutput = EditText(this).apply {
            hint = "Writer / Director output appears here..."
            setHintTextColor(Color.rgb(111, 124, 148))
            setTextColor(white)
            textSize = 14f
            minLines = 4
            gravity = Gravity.TOP
            setPadding(dp(10), dp(10), dp(10), dp(10))
            background = shape(panel2, 10)
        }
        resultCard.addView(agentOutput, matchWrap())
        resultCard.addView(actionButton("Use agent result as script", false) {
            if (agentOutput.text.isNotBlank()) script.setText(agentOutput.text)
        })
        root.addView(resultCard, matchWrap())

        sectionTitle(root, "STATUS", "07")
        val state = card()
        status = label("●  Ready — script stays on this device unless you explicitly use Cloud Brain.", teal, 12f)
        state.addView(status)
        root.addView(state, matchWrap())
        root.addView(label("QA checks, scene-by-scene synthesis, audio mixing and MP3 encoding are still under development.", muted, 11f))
    }

    private fun label(value: String, color: Int, size: Float) = TextView(this).apply {
        text = value; textSize = size; setTextColor(color); setPadding(0, dp(5), 0, dp(7))
    }
    private fun field(hintText: String, secret: Boolean = false) = EditText(this).apply {
        hint = hintText; setHintTextColor(muted); setTextColor(white); textSize = 14f
        setSingleLine(true); setPadding(dp(10), dp(9), dp(10), dp(9)); background = shape(panel2, 9)
        if (secret) inputType = android.text.InputType.TYPE_CLASS_TEXT or android.text.InputType.TYPE_TEXT_VARIATION_PASSWORD
    }
    private fun sectionTitle(root: LinearLayout, title: String, number: String) {
        val row = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER_VERTICAL; setPadding(0, dp(16), 0, dp(8)) }
        row.addView(label(title, muted, 11f), LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f))
        row.addView(label(number, accent, 11f)); root.addView(row)
        sectionAnchors[title] = row
    }

    private fun showToolsSidebar(scroll: ScrollView) {
        val drawer = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(18), dp(24), dp(18), dp(20))
            background = shape(panel, 18)
        }
        drawer.addView(label("✦  VOICEOVER STUDIO", teal, 13f))
        drawer.addView(label("TOOLS & WORKSPACE", white, 20f))
        drawer.addView(label("Jump to any section", muted, 12f))
        var activePopup: PopupWindow? = null
        val menu = listOf(
            "SCRIPT" to "SCRIPT",
            "VOICE SAMPLE" to "VOICE SAMPLE",
            "VOICE CONTROLS" to "VOICE CONTROLS",
            "GENERATE & EXPORT" to "GENERATE & EXPORT",
            "OPTIONAL CLOUD BRAIN" to "OPTIONAL CLOUD BRAIN",
            "AI MODEL CHAT" to "AI MODEL CHAT",
            "AGENT RESULT" to "AGENT RESULT",
            "STATUS" to "STATUS"
        )
        menu.forEach { (caption, key) ->
            val item = TextView(this).apply {
                text = "  ◈   $caption"
                textSize = 14f
                setTextColor(white)
                gravity = Gravity.CENTER_VERTICAL
                setPadding(dp(12), 0, dp(8), 0)
                background = shape(panel2, 10)
                isClickable = true
                isFocusable = true
                setOnClickListener {
                    val target = sectionAnchors[key]
                    if (target != null) scroll.post { scroll.smoothScrollTo(0, target.top) }
                    activePopup?.dismiss()
                }
            }
            drawer.addView(item, LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(48)
            ).apply { bottomMargin = dp(7) })
        }
        drawer.addView(actionButton("Close sidebar", false) {
            activePopup?.dismiss()
        })
        val popup = PopupWindow(drawer, dp(300), ViewGroup.LayoutParams.MATCH_PARENT, true)
        activePopup = popup
        popup.setBackgroundDrawable(shape(panel, 18))
        popup.elevation = dp(18).toFloat()
        popup.isOutsideTouchable = true
        popup.showAtLocation(scroll, Gravity.START or Gravity.TOP, dp(8), dp(28))
    }
    private fun card() = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setPadding(dp(14), dp(14), dp(14), dp(14)); background = shape(panel, 17) }
    private fun actionButton(title: String, primary: Boolean, action: () -> Unit) = Button(this).apply {
        text = title; isAllCaps = false; textSize = 13f; typeface = Typeface.DEFAULT_BOLD
        setTextColor(white); background = shape(if (primary) accent else panel2, 11); stateListAnimator = null
        setOnClickListener { action() }
        layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(48)).apply { bottomMargin = dp(7) }
    }
    private fun shape(color: Int, radius: Int) = GradientDrawable().apply { setColor(color); cornerRadius = dp(radius).toFloat() }
    private fun dp(value: Int) = (value * resources.displayMetrics.density).toInt()
    private fun matchWrap() = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply { bottomMargin = dp(7) }

    override fun onInit(result: Int) {
        ready = result == TextToSpeech.SUCCESS
        if (ready) {
            voices = tts.voices?.filter { it.locale.language == Locale.getDefault().language }?.sortedBy { it.name } ?: emptyList()
            if (voices.isEmpty()) voices = tts.voices?.sortedBy { it.name } ?: emptyList()
            runOnUiThread {
                voicePicker.adapter = ArrayAdapter(this, android.R.layout.simple_spinner_dropdown_item, voices.map { "${it.name} · ${it.locale.displayName}" })
                if (voices.isNotEmpty()) tts.voice = voices[0]
                status.text = "●  Speech engine ready. ${voices.size} installed voice(s) found."
            }
            tts.setOnUtteranceProgressListener(object : UtteranceProgressListener() {
                override fun onStart(id: String?) { runOnUiThread { status.text = "●  Generating audio..." } }
                override fun onDone(id: String?) { runOnUiThread { status.text = "●  Audio generation finished." } }
                override fun onError(id: String?) { runOnUiThread { status.text = "●  Speech generation failed. Check the installed TTS voice." } }
            })
        } else status.text = "●  Android Text-to-Speech could not initialize."
    }
    private fun applyVoiceSettings() {
        if (!ready) return
        val i = voicePicker.selectedItemPosition
        if (i in voices.indices) tts.voice = voices[i]
        tts.setSpeechRate((speed.progress.coerceAtLeast(25)) / 100f)
        tts.setPitch((pitch.progress.coerceAtLeast(25)) / 100f)
    }
    private fun speakPreview() {
        val text = script.text.toString().trim()
        if (text.isEmpty()) { status.text = "●  Enter a script first."; return }
        applyVoiceSettings()
        if (ready) tts.speak(text, TextToSpeech.QUEUE_FLUSH, null, "preview") else status.text = "●  Speech engine unavailable."
    }
    private fun generate() {
        val text = script.text.toString().trim()
        if (text.isEmpty() || !ready) { status.text = "●  Enter a script and wait for TTS to initialize."; return }
        applyVoiceSettings()
        val dir = getExternalFilesDir(android.os.Environment.DIRECTORY_MUSIC) ?: filesDir
        val out = File(dir, "voiceover-${System.currentTimeMillis()}.wav")
        latestAudio = out
        val result = tts.synthesizeToFile(text, Bundle(), out, "voiceover-file")
        status.text = if (result == TextToSpeech.SUCCESS) "●  Creating ${out.name} — wait for completion." else "●  Could not start WAV generation."
    }
    private fun playGenerated() {
        val file = latestAudio
        if (file == null || !file.exists()) { status.text = "●  Generate a WAV first."; return }
        try {
            player?.release()
            player = MediaPlayer().apply { setDataSource(file.absolutePath); prepare(); start(); setOnCompletionListener { it.release(); player = null } }
            status.text = "●  Playing generated voiceover."
        } catch (e: Exception) { status.text = "●  Playback failed: ${e.message}" }
    }
    private fun saveWav() {
        val file = latestAudio
        if (file == null || !file.exists()) { status.text = "●  Generate a WAV first."; return }
        val intent = Intent(Intent.ACTION_CREATE_DOCUMENT).apply {
            addCategory(Intent.CATEGORY_OPENABLE); type = "audio/wav"; putExtra(Intent.EXTRA_TITLE, file.name)
        }
        startActivityForResult(intent, 51)
    }
    private fun shareAudio() {
        val file = latestAudio
        if (file == null || !file.exists()) { status.text = "●  Generate a WAV first."; return }
        val uri = androidx.core.content.FileProvider.getUriForFile(this, "$packageName.fileprovider", file)
        val send = Intent(Intent.ACTION_SEND).apply { type = "audio/wav"; putExtra(Intent.EXTRA_STREAM, uri); addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION) }
        startActivity(Intent.createChooser(send, "Share voiceover"))
    }
    private fun chooseSample() {
        startActivityForResult(Intent(Intent.ACTION_OPEN_DOCUMENT).apply { addCategory(Intent.CATEGORY_OPENABLE); type = "audio/*" }, 41)
    }
    @Deprecated("Kept for Android compatibility")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        if (resultCode != Activity.RESULT_OK || data?.data == null) return
        if (requestCode == 41) { sampleUri = data.data; sampleInfo.text = "Selected audio: ${sampleUri?.lastPathSegment}"; status.text = "●  Sample selected. This does not clone a voice." }
        if (requestCode == 51) {
            val uri = data.data!!
            thread {
                try { contentResolver.openOutputStream(uri)?.use { out -> latestAudio?.inputStream()?.use { it.copyTo(out) } }
                    runOnUiThread { status.text = "●  WAV saved to your chosen folder." }
                } catch (e: Exception) { runOnUiThread { status.text = "●  Save failed: ${e.message}" } }
            }
        }
    }
    private fun startRecording() {
        if (checkSelfPermission(android.Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(arrayOf(android.Manifest.permission.RECORD_AUDIO), 42); status.text = "●  Allow microphone permission, then tap Record again."; return
        }
        try {
            val out = File(cacheDir, "voice-sample.m4a")
            recorder = MediaRecorder().apply { setAudioSource(MediaRecorder.AudioSource.MIC); setOutputFormat(MediaRecorder.OutputFormat.MPEG_4); setAudioEncoder(MediaRecorder.AudioEncoder.AAC); setOutputFile(out.absolutePath); prepare(); start() }
            sampleInfo.text = "● Recording voice sample..."; status.text = "●  Recording. Tap Stop when finished."
        } catch (e: Exception) { status.text = "●  Recording failed: ${e.message}"; recorder?.release(); recorder = null }
    }
    override fun onRequestPermissionsResult(requestCode: Int, permissions: Array<out String>, grantResults: IntArray) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        if (requestCode == 42) status.text = if (grantResults.firstOrNull() == PackageManager.PERMISSION_GRANTED) "●  Permission granted. Tap Record voice sample." else "●  Microphone permission denied."
    }
    private fun stopRecording() {
        try { val r = recorder ?: run { status.text = "●  No recording active."; return }; r.stop(); r.release(); recorder = null; sampleInfo.text = "Recorded sample saved in app cache."; status.text = "●  Recording saved. Voice cloning is not implemented." }
        catch (_: Exception) { recorder?.release(); recorder = null; status.text = "●  Recording failed. Please try again." }
    }
    private fun sendChatMessage() {
        val message = chatInput.text.toString().trim()
        if (message.isEmpty()) { status.text = "●  Type a message first."; return }
        val url = endpoint.text.toString().trim()
        val modelId = model.text.toString().trim()
        val key = apiKey.text.toString()
        if (url.isBlank() || modelId.isBlank() || key.isBlank()) {
            status.text = "●  Choose a provider, enter a model ID and add its API key."; return
        }
        chatInput.setText("")
        chatHistory.put(JSONObject().put("role", "user").put("content", message))
        chatLog.text = chatLog.text.toString() + "\n\nYou: " + message + "\n\nAI: Thinking..."
        status.text = "●  Waiting for AI model response..."
        thread {
            var connection: HttpURLConnection? = null
            try {
                connection = URL(url).openConnection() as HttpURLConnection
                connection.requestMethod = "POST"; connection.connectTimeout = 20000; connection.readTimeout = 90000
                connection.doOutput = true
                connection.setRequestProperty("Content-Type", "application/json")
                connection.setRequestProperty("Authorization", "Bearer $key")
                val messages = org.json.JSONArray().put(JSONObject().put("role", "system").put("content",
                    "You are the helpful AI assistant inside Voiceover Studio. Help with scripts, narration, directing scenes, voiceover production and audio editing."))
                for (i in 0 until chatHistory.length()) messages.put(chatHistory.getJSONObject(i))
                val body = JSONObject().put("model", modelId).put("messages", messages).toString()
                connection.outputStream.use { it.write(body.toByteArray(Charsets.UTF_8)) }
                val code = connection.responseCode
                val stream = if (code in 200..299) connection.inputStream else connection.errorStream
                val response = stream.bufferedReader().use { it.readText() }
                if (code !in 200..299) throw Exception("Provider returned HTTP " + code)
                val answer = JSONObject(response).getJSONArray("choices").getJSONObject(0).getJSONObject("message").getString("content")
                chatHistory.put(JSONObject().put("role", "assistant").put("content", answer))
                runOnUiThread {
                    chatLog.text = chatLog.text.toString().substringBefore("\n\nAI: Thinking...") + "\n\nAI: " + answer
                    status.text = "●  AI reply received from " + modelId + "."
                }
            } catch (e: Exception) {
                runOnUiThread {
                    chatLog.text = chatLog.text.toString().replace("\n\nAI: Thinking...", "\n\nAI: Error — " + e.message)
                    status.text = "●  AI chat failed: " + e.message
                }
            } finally { connection?.disconnect() }
        }
    }

    private fun runAgent(agent: String) {
        val text = script.text.toString().trim()
        if (text.isEmpty()) { status.text = "●  Enter a script first."; return }
        val url = endpoint.text.toString().trim()
        val modelId = model.text.toString().trim()
        val key = apiKey.text.toString()
        if (url.isBlank() || modelId.isBlank() || key.isBlank() || url.contains("your-provider.example")) {
            status.text = "●  Add your OpenAI-compatible endpoint, model ID and API key to use the cloud agent."; return
        }
        val prompt = if (agent == "writer")
            "Improve this narration script for natural spoken delivery. Preserve facts and meaning. Return only the revised script.\n\n$text"
        else
            "Act as a voiceover director. Split this narration into numbered scenes with short pacing and emotion notes. Preserve all wording.\n\n$text"
        status.text = "●  Sending script to your selected provider..."
        thread {
            var connection: HttpURLConnection? = null
            try {
                connection = URL(url).openConnection() as HttpURLConnection
                connection.requestMethod = "POST"; connection.connectTimeout = 20000; connection.readTimeout = 60000
                connection.doOutput = true; connection.setRequestProperty("Content-Type", "application/json")
                connection.setRequestProperty("Authorization", "Bearer $key")
                val body = JSONObject().put("model", modelId).put("messages", org.json.JSONArray().put(JSONObject().put("role", "user").put("content", prompt))).toString()
                connection.outputStream.use { it.write(body.toByteArray(Charsets.UTF_8)) }
                val stream = if (connection.responseCode in 200..299) connection.inputStream else connection.errorStream
                val response = stream.bufferedReader().use { it.readText() }
                if (connection.responseCode !in 200..299) throw Exception("Provider HTTP ${connection.responseCode}: ${response.take(300)}")
                val answer = JSONObject(response).getJSONArray("choices").getJSONObject(0).getJSONObject("message").getString("content")
                runOnUiThread { agentOutput.setText(answer); status.text = "●  $agent agent finished. Review before using the result." }
            } catch (e: Exception) { runOnUiThread { status.text = "●  Cloud agent error: ${e.message}" } }
            finally { connection?.disconnect() }
        }
    }
    override fun onDestroy() {
        try { recorder?.stop() } catch (_: Exception) { }
        recorder?.release(); player?.release()
        if (::tts.isInitialized) { tts.stop(); tts.shutdown() }
        super.onDestroy()
    }
}
