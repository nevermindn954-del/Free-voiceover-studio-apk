package com.nevermind.voicestudio

import android.app.Activity
import android.content.Intent
import android.media.MediaRecorder
import android.net.Uri
import android.os.Bundle
import android.speech.tts.TextToSpeech
import android.speech.tts.UtteranceProgressListener
import android.view.Gravity
import android.view.ViewGroup
import android.widget.*
import java.io.File
import java.util.Locale

class MainActivity : Activity(), TextToSpeech.OnInitListener {
    private lateinit var tts: TextToSpeech
    private lateinit var script: EditText
    private lateinit var status: TextView
    private lateinit var sampleInfo: TextView
    private var recorder: MediaRecorder? = null
    private var sampleUri: Uri? = null
    private var ready = false

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        tts = TextToSpeech(this, this)
        buildScreen()
    }

    private fun buildScreen() {
        val scroll = ScrollView(this)
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(24, 28, 24, 28)
            setBackgroundColor(0xFFF5F6FA.toInt())
        }
        scroll.addView(root)
        setContentView(scroll)

        root.addView(TextView(this).apply {
            text = "VOICEOVER STUDIO"
            textSize = 13f
            setTextColor(0xFF52627A.toInt())
        })
        root.addView(TextView(this).apply {
            text = "Create your voiceover"
            textSize = 27f
            setTextColor(0xFF151B2C.toInt())
            setPadding(0, 8, 0, 18)
        })
        root.addView(label("Your script"))
        script = EditText(this).apply {
            hint = "Paste or write your narration here..."
            minLines = 7
            gravity = Gravity.TOP
            setTextSize(16f)
            setPadding(14, 14, 14, 14)
            setBackgroundColor(0xFFFFFFFF.toInt())
        }
        root.addView(script, matchWrap())

        root.addView(label("Voice sample"))
        sampleInfo = label("No voice sample selected")
        root.addView(sampleInfo)
        root.addView(button("Choose audio sample") { chooseSample() })
        root.addView(button("Record voice sample") { startRecording() })
        root.addView(button("Stop recording") { stopRecording() })

        root.addView(label("Voice engine"))
        root.addView(label("Android system Text-to-Speech (available offline if a voice is installed)"))

        root.addView(button("Generate voiceover") { generate() })
        root.addView(button("Listen to script") { speakPreview() })

        status = label("Ready. Your script stays on this device.")
        root.addView(status)

        root.addView(label("Workflow agents"))
        listOf("Writer", "Director", "Voice", "QA", "Mixer").forEach {
            root.addView(label("• $it — integration planned for a later build"))
        }
        root.addView(label("Cloud Brain is optional and is not connected in this first build."))
    }

    private fun label(value: String) = TextView(this).apply {
        text = value
        textSize = 15f
        setTextColor(0xFF263247.toInt())
        setPadding(0, 16, 0, 8)
    }

    private fun button(value: String, action: () -> Unit) = Button(this).apply {
        text = value
        isAllCaps = false
        setOnClickListener { action() }
    }

    private fun matchWrap() = LinearLayout.LayoutParams(
        ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT
    ).apply { bottomMargin = 8 }

    private fun chooseSample() {
        val intent = Intent(Intent.ACTION_OPEN_DOCUMENT).apply {
            addCategory(Intent.CATEGORY_OPENABLE)
            type = "audio/*"
        }
        startActivityForResult(intent, 41)
    }

    @Deprecated("Deprecated Android callback retained for broad device compatibility")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        if (requestCode == 41 && resultCode == Activity.RESULT_OK) {
            sampleUri = data?.data
            sampleInfo.text = "Selected sample: ${sampleUri?.lastPathSegment ?: "audio file"}"
            status.text = "Sample selected. This MVP stores the reference; it does not clone the voice yet."
        }
    }

    private fun startRecording() {
        try {
            val out = File(cacheDir, "voice-sample.m4a")
            recorder = MediaRecorder().apply {
                setAudioSource(MediaRecorder.AudioSource.MIC)
                setOutputFormat(MediaRecorder.OutputFormat.MPEG_4)
                setAudioEncoder(MediaRecorder.AudioEncoder.AAC)
                setOutputFile(out.absolutePath)
                prepare()
                start()
            }
            sampleInfo.text = "Recording voice sample..."
            status.text = "Recording. Tap Stop recording when finished."
        } catch (e: Exception) {
            status.text = "Recording failed: ${e.message}"
            recorder?.release()
            recorder = null
        }
    }

    private fun stopRecording() {
        try {
            val active = recorder ?: run { status.text = "No recording is active."; return }
            active.stop()
            active.release()
            recorder = null
            sampleInfo.text = "Recorded sample saved on this device."
            status.text = "Recording saved. Voice cloning is not part of this first MVP."
        } catch (e: Exception) {
            status.text = "Could not finish recording. Try recording again."
            recorder?.release()
            recorder = null
        }
    }

    override fun onInit(result: Int) {
        ready = result == TextToSpeech.SUCCESS
        if (ready) {
            tts.language = Locale.getDefault()
            tts.setOnUtteranceProgressListener(object : UtteranceProgressListener() {
                override fun onStart(id: String?) { runOnUiThread { status.text = "Generating audio..." } }
                override fun onDone(id: String?) { runOnUiThread { status.text = "Audio saved in app storage." } }
                override fun onError(id: String?) { runOnUiThread { status.text = "Speech generation failed. Check installed TTS voices." } }
            })
        } else {
            status.text = "Android Text-to-Speech could not initialize."
        }
    }

    private fun generate() {
        val text = script.text.toString().trim()
        if (text.isEmpty()) { status.text = "Please enter a script first."; return }
        if (!ready) { status.text = "Speech engine is still starting or unavailable."; return }
        val output = File(getExternalFilesDir(null), "voiceover-${System.currentTimeMillis()}.wav")
        val params = Bundle()
        val result = tts.synthesizeToFile(text, params, output, "voiceover-file")
        status.text = if (result == TextToSpeech.SUCCESS) {
            "Audio generation requested. Output: ${output.name}"
        } else {
            "Could not start speech generation."
        }
    }

    private fun speakPreview() {
        val text = script.text.toString().trim()
        if (text.isEmpty()) { status.text = "Please enter a script first."; return }
        if (ready) tts.speak(text, TextToSpeech.QUEUE_FLUSH, null, "preview")
        else status.text = "Speech engine is not ready."
    }

    override fun onDestroy() {
        try { recorder?.stop() } catch (_: Exception) { }
        recorder?.release()
        if (::tts.isInitialized) { tts.stop(); tts.shutdown() }
        super.onDestroy()
    }
}
