package com.nevermind.voicestudio

import android.app.Activity
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.media.MediaRecorder
import android.net.Uri
import android.os.Bundle
import android.speech.tts.TextToSpeech
import android.speech.tts.UtteranceProgressListener
import android.view.Gravity
import android.view.View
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
        window.decorView.systemUiVisibility = 0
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

        val top = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
        }
        val brand = TextView(this).apply {
            text = "✦  VOICEOVER STUDIO"
            textSize = 13f
            letterSpacing = 0.12f
            setTextColor(teal)
            typeface = Typeface.DEFAULT_BOLD
        }
        top.addView(brand, LinearLayout.LayoutParams(0, dp(40), 1f))
        val version = TextView(this).apply {
            text = "MVP  01"
            textSize = 11f
            setTextColor(muted)
            setPadding(dp(10), dp(7), dp(10), dp(7))
            background = shape(panel2, 18)
        }
        top.addView(version)
        root.addView(top)

        root.addView(TextView(this).apply {
            text = "Your voice.\nYour story."
            textSize = 31f
            setTextColor(white)
            typeface = Typeface.create("sans-serif", Typeface.BOLD)
            setPadding(0, dp(18), 0, dp(5))
        })
        root.addView(TextView(this).apply {
            text = "Turn a script into narration."
            textSize = 14f
            setTextColor(muted)
            setPadding(0, 0, 0, dp(20))
        })

        sectionTitle(root, "SCRIPT", "01")
        val editorCard = card()
        script = EditText(this).apply {
            hint = "Paste or write your narration here..."
            setHintTextColor(Color.rgb(111, 124, 148))
            setTextColor(white)
            textSize = 16f
            minLines = 7
            gravity = Gravity.TOP
            setPadding(dp(14), dp(14), dp(14), dp(14))
            background = null
            setSingleLine(false)
        }
        editorCard.addView(script, matchWrap())
        root.addView(editorCard, matchWrap())

        sectionTitle(root, "VOICE SAMPLE", "02")
        val sampleCard = card()
        sampleInfo = TextView(this).apply {
            text = "No voice sample selected"
            textSize = 13f
            setTextColor(muted)
            setPadding(0, 0, 0, dp(12))
        }
        sampleCard.addView(sampleInfo)
        sampleCard.addView(actionButton("Choose audio sample", false) { chooseSample() })
        sampleCard.addView(actionButton("Record voice sample", false) { startRecording() })
        sampleCard.addView(actionButton("Stop recording", false) { stopRecording() })
        root.addView(sampleCard, matchWrap())

        sectionTitle(root, "VOICE ENGINE", "03")
        val engineCard = card()
        engineCard.addView(TextView(this).apply {
            text = "ANDROID SYSTEM TTS"
            textSize = 12f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(teal)
        })
        engineCard.addView(TextView(this).apply {
            text = "Uses the speech voices installed on your phone. Offline use depends on your selected voice pack."
            textSize = 13f
            setTextColor(muted)
            setPadding(0, dp(7), 0, dp(8))
        })
        engineCard.addView(actionButton("▶   Listen to script", false) { speakPreview() })
        engineCard.addView(actionButton("✦   Generate voiceover", true) { generate() })
        root.addView(engineCard, matchWrap())

        sectionTitle(root, "STATUS", "04")
        val statusCard = card()
        status = TextView(this).apply {
            text = "●  Ready — your script stays on this device."
            textSize = 13f
            setTextColor(teal)
        }
        statusCard.addView(status)
        root.addView(statusCard, matchWrap())

        sectionTitle(root, "STUDIO WORKFLOW", "05")
        val agents = card()
        listOf(
            "✎   Writer" to "Script cleanup · planned",
            "◈   Director" to "Scene pacing · planned",
            "♫   Voice" to "Speech synthesis · Android TTS active",
            "✓   QA" to "Audio checks · planned",
            "▤   Mixer" to "Combine and export · planned"
        ).forEach { (name, detail) ->
            val line = LinearLayout(this).apply {
                orientation = LinearLayout.VERTICAL
                setPadding(0, dp(7), 0, dp(7))
            }
            line.addView(TextView(this).apply {
                text = name
                textSize = 14f
                typeface = Typeface.DEFAULT_BOLD
                setTextColor(white)
            })
            line.addView(TextView(this).apply {
                text = detail
                textSize = 12f
                setTextColor(muted)
                setPadding(0, dp(3), 0, 0)
            })
            agents.addView(line)
            if (name != "▤   Mixer") agents.addView(View(this).apply { setBackgroundColor(Color.rgb(43, 51, 69)) },
                LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(1)))
        }
        root.addView(agents, matchWrap())
        root.addView(TextView(this).apply {
            text = "Cloud Brain is optional and is not connected in this build."
            textSize = 11f
            setTextColor(muted)
            setPadding(0, dp(14), 0, 0)
            gravity = Gravity.CENTER
        })
    }

    private fun sectionTitle(root: LinearLayout, title: String, number: String) {
        val row = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            setPadding(0, dp(15), 0, dp(9))
        }
        row.addView(TextView(this).apply {
            text = title
            textSize = 11f
            letterSpacing = 0.13f
            typeface = Typeface.DEFAULT_BOLD
            setTextColor(muted)
        }, LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f))
        row.addView(TextView(this).apply {
            text = number
            textSize = 11f
            setTextColor(accent)
        })
        root.addView(row)
    }

    private fun card() = LinearLayout(this).apply {
        orientation = LinearLayout.VERTICAL
        setPadding(dp(15), dp(15), dp(15), dp(15))
        background = shape(panel, 18)
    }

    private fun actionButton(title: String, primary: Boolean, action: () -> Unit) = Button(this).apply {
        text = title
        isAllCaps = false
        textSize = 14f
        typeface = Typeface.DEFAULT_BOLD
        setTextColor(white)
        background = shape(if (primary) accent else panel2, 12)
        stateListAnimator = null
        setPadding(dp(10), dp(5), dp(10), dp(5))
        setOnClickListener { action() }
        layoutParams = LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, dp(50)
        ).apply { bottomMargin = dp(8) }
    }

    private fun shape(color: Int, radius: Int) = GradientDrawable().apply {
        setColor(color)
        cornerRadius = dp(radius).toFloat()
    }

    private fun dp(value: Int) = (value * resources.displayMetrics.density).toInt()

    private fun matchWrap() = LinearLayout.LayoutParams(
        ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT
    ).apply { bottomMargin = dp(8) }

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
            sampleInfo.text = "Selected: ${sampleUri?.lastPathSegment ?: "audio file"}"
            status.text = "●  Sample selected. This build does not clone voices."
        }
    }

    private fun startRecording() {
        if (checkSelfPermission(android.Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(arrayOf(android.Manifest.permission.RECORD_AUDIO), 42)
            status.text = "●  Microphone permission requested. Tap Record again after allowing it."
            return
        }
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
            sampleInfo.text = "● Recording voice sample..."
            status.text = "●  Recording. Tap Stop recording when finished."
        } catch (e: Exception) {
            status.text = "●  Recording failed: ${e.message}"
            recorder?.release()
            recorder = null
        }
    }

    override fun onRequestPermissionsResult(requestCode: Int, permissions: Array<out String>, grantResults: IntArray) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        if (requestCode == 42 && grantResults.isNotEmpty() && grantResults[0] == PackageManager.PERMISSION_GRANTED) {
            status.text = "●  Microphone permission granted. Tap Record voice sample."
        } else if (requestCode == 42) {
            status.text = "●  Microphone permission denied."
        }
    }

    private fun stopRecording() {
        try {
            val active = recorder ?: run { status.text = "●  No recording is active."; return }
            active.stop()
            active.release()
            recorder = null
            sampleInfo.text = "Recorded sample saved on this device."
            status.text = "●  Recording saved. Voice cloning is not included yet."
        } catch (e: Exception) {
            status.text = "●  Could not finish recording. Try again."
            recorder?.release()
            recorder = null
        }
    }

    override fun onInit(result: Int) {
        ready = result == TextToSpeech.SUCCESS
        if (ready) {
            tts.language = Locale.getDefault()
            tts.setOnUtteranceProgressListener(object : UtteranceProgressListener() {
                override fun onStart(id: String?) { runOnUiThread { status.text = "●  Generating audio..." } }
                override fun onDone(id: String?) { runOnUiThread { status.text = "●  Audio saved in app storage." } }
                override fun onError(id: String?) { runOnUiThread { status.text = "●  Speech generation failed. Check installed TTS voices." } }
            })
        } else {
            status.text = "●  Android Text-to-Speech could not initialize."
        }
    }

    private fun generate() {
        val text = script.text.toString().trim()
        if (text.isEmpty()) { status.text = "●  Please enter a script first."; return }
        if (!ready) { status.text = "●  Speech engine is still starting or unavailable."; return }
        val output = File(getExternalFilesDir(null), "voiceover-${System.currentTimeMillis()}.wav")
        val result = tts.synthesizeToFile(text, Bundle(), output, "voiceover-file")
        status.text = if (result == TextToSpeech.SUCCESS) {
            "●  Audio generation requested: ${output.name}"
        } else {
            "●  Could not start speech generation."
        }
    }

    private fun speakPreview() {
        val text = script.text.toString().trim()
        if (text.isEmpty()) { status.text = "●  Please enter a script first."; return }
        if (ready) tts.speak(text, TextToSpeech.QUEUE_FLUSH, null, "preview")
        else status.text = "●  Speech engine is not ready."
    }

    override fun onDestroy() {
        try { recorder?.stop() } catch (_: Exception) { }
        recorder?.release()
        if (::tts.isInitialized) { tts.stop(); tts.shutdown() }
        super.onDestroy()
    }
}
