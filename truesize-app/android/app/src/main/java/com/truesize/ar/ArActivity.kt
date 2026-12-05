package com.truesize.ar

import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.util.Log
import android.view.MotionEvent
import android.view.View
import android.widget.FrameLayout
import android.widget.ProgressBar
import android.widget.TextView
import androidx.appcompat.app.AppCompatActivity
import androidx.core.view.ViewCompat
import androidx.core.view.WindowCompat
import androidx.core.view.WindowInsetsCompat
import androidx.core.view.updatePadding
import androidx.lifecycle.lifecycleScope
import com.google.ar.core.CameraConfig
import com.google.ar.core.CameraConfigFilter
import com.google.ar.core.Config
import com.google.ar.core.Frame
import com.google.ar.core.DepthPoint
import com.google.ar.core.Point
import com.google.ar.core.Plane
import com.google.ar.core.Pose
import com.google.ar.core.Session
import com.google.ar.core.TrackingFailureReason
import com.google.ar.core.TrackingState
import io.github.sceneview.ar.ARSceneView
import io.github.sceneview.ar.arcore.position
import io.github.sceneview.ar.getDescription
import io.github.sceneview.ar.node.AnchorNode
import io.github.sceneview.gesture.GestureDetector
import io.github.sceneview.math.Position
import io.github.sceneview.math.Rotation
import io.github.sceneview.node.ModelNode
import io.github.sceneview.node.Node
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.File
import java.net.HttpURLConnection
import java.net.URL
import java.util.EnumSet
import kotlin.math.abs
import kotlin.math.atan2
import kotlin.math.max
import kotlin.math.min
import kotlin.math.roundToInt

/**
 * Places one product at 100% size.
 *
 * Why this is steadier than in-browser AR: the product is attached to an ARCore anchor on the
 * detected plane, so it stays fixed in the room while ARCore refines its map. It never follows
 * the latest hit test once placed. Scale is never editable, so the size cannot drift.
 */
class ArActivity : AppCompatActivity() {

    private enum class Step { LOADING, SCANNING, AIMING, PLACED, FAILED }

    private lateinit var sceneView: ARSceneView
    private lateinit var aim: View
    private lateinit var titleView: TextView
    private lateinit var sizeView: TextView
    private lateinit var card: View
    private lateinit var spinner: ProgressBar
    private lateinit var hintTitle: TextView
    private lateinit var hintText: TextView
    private lateinit var placedHint: View
    private lateinit var actions: View
    private lateinit var lightButton: TextView

    private var step = Step.LOADING
    private var modelNode: ModelNode? = null
    private var deskLampLight: DeskLampLight? = null
    private var previewNode: Node? = null
    private var anchorNode: AnchorNode? = null
    private var lastHit: Target? = null
    private var trackingProblem: TrackingFailureReason? = null
    private var shownHint: Pair<String, String?>? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        WindowCompat.setDecorFitsSystemWindows(window, false)
        setContentView(R.layout.activity_ar)

        aim = findViewById(R.id.aim)
        titleView = findViewById(R.id.title)
        sizeView = findViewById(R.id.size)
        card = findViewById(R.id.card)
        spinner = findViewById(R.id.spinner)
        hintTitle = findViewById(R.id.hintTitle)
        hintText = findViewById(R.id.hintText)
        placedHint = findViewById(R.id.placedHint)
        actions = findViewById(R.id.actions)
        lightButton = findViewById(R.id.lampLight)

        val root = findViewById<FrameLayout>(R.id.root)
        ViewCompat.setOnApplyWindowInsetsListener(root) { _, insets ->
            val bars = insets.getInsets(WindowInsetsCompat.Type.systemBars())
            findViewById<View>(R.id.topBar).updatePadding(top = bars.top + dp(8))
            findViewById<View>(R.id.bottom).updatePadding(bottom = bars.bottom + dp(16))
            insets
        }

        findViewById<View>(R.id.close).setOnClickListener { finish() }
        findViewById<View>(R.id.done).setOnClickListener { finish() }
        findViewById<View>(R.id.move).setOnClickListener { pickUp() }
        lightButton.setOnClickListener {
            deskLampLight?.toggle()
            refreshLightButton()
        }

        sceneView = ARSceneView(
            context = this,
            sharedActivity = this,
            sharedLifecycle = lifecycle,
            sessionCameraConfig = ::pickCamera,
            sessionConfiguration = ::configure,
        ).apply {
            planeRenderer.isEnabled = true
            planeRenderer.isVisible = true
            planeRenderer.isShadowReceiver = true
            onSessionUpdated = { session, frame -> onFrame(session, frame) }
            onTrackingFailureChanged = { reason -> trackingProblem = reason; refreshHint() }
            onSessionFailed = { e -> fail(getString(R.string.ar_failed_title), e.message) }
            onGestureListener = object : GestureDetector.SimpleOnGestureListener() {
                override fun onSingleTapConfirmed(e: MotionEvent, node: io.github.sceneview.node.Node?) {
                    if (step == Step.AIMING) place()
                }
            }
        }
        root.addView(sceneView, 0, FrameLayout.LayoutParams(-1, -1))

        open(intent)
    }

    /**
     * Lists every ARCore camera mode in the log and picks one. Testing only: start with
     * `am start -n com.truesize.ar/.ArActivity --ei cfg N` to force mode N (default: ARCore's own).
     */
    private fun pickCamera(session: Session): CameraConfig {
        val filter = CameraConfigFilter(session).apply {
            targetFps = EnumSet.allOf(CameraConfig.TargetFps::class.java)
            depthSensorUsage = EnumSet.allOf(CameraConfig.DepthSensorUsage::class.java)
            stereoCameraUsage = EnumSet.allOf(CameraConfig.StereoCameraUsage::class.java)
        }
        runCatching { File(getExternalFilesDir(null), "camcfg.txt").delete() }
        val all = session.getSupportedCameraConfigs(filter)
        all.forEachIndexed { i, c ->
            note("camcfg $i: id=${c.cameraId} image=${c.imageSize} texture=${c.textureSize} " +
                "fps=${c.fpsRange} depthSensor=${c.depthSensorUsage} stereo=${c.stereoCameraUsage}")
        }
        val want = intent.getIntExtra("cfg", -1)
        val chosen = all.getOrNull(want) ?: session.cameraConfig
        note("camcfg chosen=${if (want in all.indices) want else "default"} id=${chosen.cameraId} " +
            "image=${chosen.imageSize} texture=${chosen.textureSize} fps=${chosen.fpsRange}")
        return chosen
    }

    /** OPPO drops app log lines during start-up, so test notes also go to a file adb can read. */
    private fun note(line: String) {
        Log.d("TrueSizeAR", line)
        runCatching { File(getExternalFilesDir(null), "camcfg.txt").appendText(line + "\n") }
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        // Tapping the home-screen icon while a product is open must not drop it:
        // only a new product link replaces the current one.
        if (linkOf(intent) == null) return
        setIntent(intent)
        open(intent)
    }

    private fun linkOf(intent: Intent?): Pair<String, String?>? {
        val data: Uri = intent?.data ?: return null
        val model = data.getQueryParameter("model") ?: return null
        if (!(model.startsWith("https://") || model.startsWith("http://"))) return null
        return model to data.getQueryParameter("title")
    }

    /** Settings that matter for a true-size, steady placement. */
    private fun configure(session: Session, config: Config) {
        config.planeFindingMode = Config.PlaneFindingMode.HORIZONTAL
        // Depth on: the phone finds surfaces much faster with it. With it off, the OPPO test phone
        // often found no surface at all. Test without it: am start ... --ez nodepth true
        config.depthMode =
            if (!intent.getBooleanExtra("nodepth", false) && session.isDepthModeSupported(Config.DepthMode.AUTOMATIC)) Config.DepthMode.AUTOMATIC
            else Config.DepthMode.DISABLED
        // Instant placement guesses the distance first and corrects it later, which shows the
        // product at the wrong size for a moment. Off: we only place on a measured plane.
        config.instantPlacementMode = Config.InstantPlacementMode.DISABLED
        config.focusMode = Config.FocusMode.AUTO
        config.lightEstimationMode = Config.LightEstimationMode.ENVIRONMENTAL_HDR
        config.updateMode = Config.UpdateMode.LATEST_CAMERA_IMAGE
    }

    // ---------------------------------------------------------------- loading

    private fun open(intent: Intent) {
        val prefs = getSharedPreferences("last", MODE_PRIVATE)
        // Opened from the home-screen icon: show the last product again instead of a dead end.
        val link = linkOf(intent) ?: prefs.getString("model", null)?.let { it to prefs.getString("title", null) }
        val (model, title) = link ?: (null to null)
        titleView.text = title ?: getString(R.string.app_name)
        sizeView.text = ""
        if (model == null) {
            fail(getString(R.string.no_model_title), getString(R.string.no_model_text))
            return
        }
        clearModel()
        step = Step.LOADING
        refreshHint()
        lifecycleScope.launch {
            val saved = File(filesDir, "last.glb")
            val fresh = runCatching { withContext(Dispatchers.IO) { download(model) } }.getOrNull()
            if (fresh != null) {
                runCatching { withContext(Dispatchers.IO) { fresh.copyTo(saved, overwrite = true) } }
                prefs.edit().putString("model", model).putString("title", title).apply()
            }
            // Laptop or tunnel offline: the same product still opens from the saved copy.
            val file = fresh ?: saved.takeIf { it.exists() && prefs.getString("model", null) == model }
            if (file == null) {
                fail(getString(R.string.load_failed_title), getString(R.string.load_failed_text))
                return@launch
            }
            val instance = runCatching { sceneView.modelLoader.createModelInstance(file) }.getOrNull()
            if (instance == null) {
                fail(getString(R.string.load_failed_title), getString(R.string.load_failed_text))
                return@launch
            }
            // No scaleToUnits and no re-centring: the file is already in metres with its base at
            // y = 0 (backend rule), so 1 unit here is 1 real metre.
            val node = ModelNode(modelInstance = instance, autoAnimate = false).apply {
                isShadowCaster = true
                isEditable = true
                isPositionEditable = false   // a drag moves the anchor (parent) instead
                isRotationEditable = true    // twist turns it around the vertical axis
                isScaleEditable = false      // size is fixed at 100%
            }
            val ext = node.extents
            val lengthCm = max(ext.x, ext.z) * 100f
            val widthCm = min(ext.x, ext.z) * 100f
            val heightCm = ext.y * 100f
            sizeView.text = "100% size · ${fmt(lengthCm)} × ${fmt(widthCm)} × ${fmt(heightCm)} cm"

            val preview = Node(sceneView.engine).apply { isVisible = false }
            preview.addChildNode(node)
            sceneView.addChildNode(preview)
            previewNode = preview
            modelNode = node
            deskLampLight = DeskLampLight.attach(node, sceneView.modelLoader)
            step = Step.SCANNING
            refreshHint()
        }
    }

    private fun download(url: String): File {
        val out = File(cacheDir, "model.glb")
        val conn = (URL(url).openConnection() as HttpURLConnection).apply {
            connectTimeout = 15000
            readTimeout = 30000
            instanceFollowRedirects = true
        }
        try {
            check(conn.responseCode in 200..299) { "HTTP ${conn.responseCode}" }
            conn.inputStream.use { input -> out.outputStream().use { input.copyTo(it) } }
        } finally {
            conn.disconnect()
        }
        return out
    }

    private fun clearModel() {
        deskLampLight?.detach(sceneView.modelLoader)
        deskLampLight = null
        anchorNode?.let { sceneView.removeChildNode(it); it.destroy() }
        previewNode?.let { sceneView.removeChildNode(it) }
        modelNode?.destroy()
        previewNode?.destroy()
        anchorNode = null; previewNode = null; modelNode = null; lastHit = null
    }

    override fun onDestroy() {
        deskLampLight?.cancelFade()
        super.onDestroy()
    }

    // ---------------------------------------------------------------- per frame

    private fun onFrame(session: Session, frame: Frame) {
        if (step != Step.SCANNING && step != Step.AIMING) return
        val preview = previewNode ?: return
        if (frame.camera.trackingState != TrackingState.TRACKING) {
            preview.isVisible = false
            return
        }
        val found = findTarget(session, frame)
        lastHit = found
        if (found == null) {
            preview.isVisible = false
            val anyPlane = upPlanes(session).isNotEmpty()
            if (scanSince == 0L) scanSince = System.currentTimeMillis()
            val slow = System.currentTimeMillis() - scanSince > 8000
            setStep(Step.SCANNING, when { anyPlane -> "no_surface"; slow -> "plain"; else -> "scan" })
            return
        }
        scanSince = 0L
        // Preview only: ease toward the hit so it does not shake while aiming.
        val target = found.pose.position
        val current = preview.worldPosition
        val far = (target - current).let { it.x * it.x + it.y * it.y + it.z * it.z } > 0.25f
        preview.worldPosition = if (!preview.isVisible || far) target else current + (target - current) * 0.35f
        preview.worldRotation = Rotation(y = yawFacingCamera(frame, target))
        preview.isVisible = true
        setStep(Step.AIMING)
    }

    /** Where the product would stand, and the plane to attach it to (null: a single depth point). */
    private class Target(val pose: Pose, val plane: Plane?)

    private var scanSince = 0L
    private var lastLog = 0L

    private fun upPlanes(session: Session) = session.getAllTrackables(Plane::class.java).filter {
        it.type == Plane.Type.HORIZONTAL_UPWARD_FACING && it.trackingState == TrackingState.TRACKING && it.subsumedBy == null
    }

    /**
     * The surface under the centre of the screen, best first:
     * 1. a measured plane, inside the area ARCore has seen (floor, table, desk);
     * 2. the floor plane extended past its seen area. A plain floor is hard to see as a whole,
     *    but it is flat, so once one patch is measured its height holds across the room;
     * 3. a depth point facing up (depth works on some surfaces with too little texture for planes).
     */
    private fun findTarget(session: Session, frame: Frame): Target? {
        val hits = frame.hitTest(sceneView.width / 2f, sceneView.height / 2f)
        val cam = frame.camera.pose
        val z = cam.zAxis  // the camera looks along -z
        val dirY = -z[1]
        val planes = upPlanes(session)

        // Where the centre ray meets each plane's level, nearest first. The nearest surface wins:
        // a table in front must never be skipped for the floor behind or below it, or the product
        // lands far away and looks tiny.
        class Cand(val plane: Plane, val t: Float, val pose: Pose, val inside: Boolean, val over: Float)
        val cands = if (dirY > -0.03f) emptyList() else planes.mapNotNull { plane ->
            val py = plane.centerPose.ty()
            val t = (py - cam.ty()) / dirY
            if (t < 0.05f || t > 8f) return@mapNotNull null
            val pose = Pose.makeTranslation(cam.tx() - z[0] * t, py, cam.tz() - z[2] * t)
            val local = plane.centerPose.inverse().transformPoint(floatArrayOf(pose.tx(), pose.ty(), pose.tz()))
            val over = max(max(abs(local[0]) - plane.extentX / 2f, abs(local[2]) - plane.extentZ / 2f), 0f)
            Cand(plane, t, pose, plane.isPoseInPolygon(pose), over)
        }.sortedBy { it.t }

        // 1. nearest plane the ray lands on, or within 30 cm of its seen area
        // 2. else the floor (lowest plane, 50 cm or more below the phone), extended across the room
        val pick = cands.firstOrNull { it.inside || it.over < 0.3f }
            ?: cands.filter { cam.ty() - it.plane.centerPose.ty() > 0.5f }.maxByOrNull { it.t }

        val now = System.currentTimeMillis()
        if (now - lastLog > 500) {
            lastLog = now
            Log.d("TrueSizeAR", "camY=%.2f dirY=%.2f planes=%s pick=%s".format(
                cam.ty(), dirY,
                cands.joinToString { "[y=%.2f t=%.2f in=%b over=%.2f]".format(it.plane.centerPose.ty(), it.t, it.inside, it.over) },
                pick?.let { "y=%.2f dist=%.2fm".format(it.plane.centerPose.ty(), it.t) } ?: "none"))
        }
        if (pick != null) return Target(pick.pose, pick.plane)

        hits.firstOrNull {
            val t = it.trackable
            (t is DepthPoint || t is Point) && t.trackingState == TrackingState.TRACKING &&
                it.hitPose.yAxis[1] > 0.9f   // surface normal points up
        }?.let { return Target(it.hitPose, null) }
        return null
    }

    /** Yaw (degrees) that turns the product's front (+z) toward the camera. */
    private fun yawFacingCamera(frame: Frame, at: Position): Float {
        val cam = frame.camera.pose
        val dx = cam.tx() - at.x
        val dz = cam.tz() - at.z
        return Math.toDegrees(atan2(dx, dz).toDouble()).toFloat()
    }

    // ---------------------------------------------------------------- placing

    private fun place() {
        val hit = lastHit ?: return
        val model = modelNode ?: return
        val preview = previewNode ?: return
        val frame = sceneView.frame ?: return
        val session = sceneView.session ?: return

        // Anchor with an upright pose (no plane tilt or arbitrary plane yaw); the product's turn
        // lives on the model node, so dragging the anchor keeps the user's chosen direction.
        // Attached to the plane when there is one, so it follows that plane's corrections.
        val p = hit.pose
        val upright = Pose.makeTranslation(p.tx(), p.ty(), p.tz())
        val anchor = runCatching { hit.plane?.createAnchor(upright) ?: session.createAnchor(upright) }
            .getOrNull() ?: return
        val yaw = yawFacingCamera(frame, p.position)

        val node = AnchorNode(sceneView.engine, anchor).apply {
            isEditable = true
            isPositionEditable = true
            // drag along horizontal planes only
            moveHitTest = { f, e ->
                f.hitTest(e).firstOrNull {
                    val t = it.trackable
                    // no polygon check: a drag may go past the patch ARCore has seen
                    t is Plane && t.type == Plane.Type.HORIZONTAL_UPWARD_FACING &&
                        t.trackingState == TrackingState.TRACKING
                }
            }
            // keep the anchor upright while dragging
            onMove = { _, _, pos -> pose = Pose.makeTranslation(pos.x, pos.y, pos.z); false }
        }
        preview.removeChildNode(model)
        node.addChildNode(model)
        model.position = Position(0f, 0f, 0f)
        model.rotation = Rotation(y = yaw)
        sceneView.addChildNode(node)
        preview.isVisible = false
        anchorNode = node

        sceneView.planeRenderer.isVisible = false
        setStep(Step.PLACED)
    }

    /** Back to aiming, so the product can be placed somewhere else. */
    private fun pickUp() {
        val model = modelNode ?: return
        val preview = previewNode ?: return
        anchorNode?.let {
            it.removeChildNode(model)
            sceneView.removeChildNode(it)
            it.destroy()
        }
        anchorNode = null
        model.position = Position(0f, 0f, 0f)
        model.rotation = Rotation(0f, 0f, 0f)
        preview.addChildNode(model)
        preview.isVisible = false
        sceneView.planeRenderer.isVisible = true
        setStep(Step.SCANNING, "scan")
    }

    // ---------------------------------------------------------------- UI

    private var scanKind = "scan"

    private fun setStep(s: Step, kind: String = scanKind) {
        if (s == step && kind == scanKind) return
        step = s
        scanKind = kind
        refreshHint()
    }

    private fun refreshHint() {
        val problem = trackingProblem?.takeIf { it != TrackingFailureReason.NONE }
        val (title, text) = when {
            step == Step.FAILED -> shownHint ?: return
            step == Step.LOADING -> getString(R.string.loading_model) to null
            problem != null && step != Step.PLACED -> getString(R.string.hint_scan_title) to problem.getDescription(this)
            step == Step.SCANNING && scanKind == "plain" ->
                getString(R.string.hint_scan_title) to getString(R.string.hint_plain_text)
            step == Step.SCANNING && scanKind == "no_surface" ->
                getString(R.string.hint_no_surface_title) to getString(R.string.hint_no_surface_text)
            step == Step.SCANNING -> getString(R.string.hint_scan_title) to getString(R.string.hint_scan_text)
            step == Step.AIMING -> getString(R.string.hint_aim_title) to getString(R.string.hint_aim_text)
            else -> "" to null
        }
        val placed = step == Step.PLACED
        card.visibility = if (placed) View.GONE else View.VISIBLE
        placedHint.visibility = if (placed) View.VISIBLE else View.GONE
        actions.visibility = if (placed) View.VISIBLE else View.GONE
        refreshLightButton()
        aim.visibility = if (step == Step.SCANNING || step == Step.AIMING) View.VISIBLE else View.GONE
        spinner.visibility = if (step == Step.LOADING || step == Step.SCANNING) View.VISIBLE else View.GONE
        hintTitle.text = title
        hintText.text = text ?: ""
        hintText.visibility = if (text.isNullOrBlank()) View.GONE else View.VISIBLE
    }

    private fun refreshLightButton() {
        val lamp = deskLampLight
        lightButton.visibility = if (step == Step.PLACED && lamp != null) View.VISIBLE else View.GONE
        lightButton.setText(if (lamp?.isOn == true) R.string.light_off else R.string.light_on)
    }

    private fun fail(title: String, text: String?) {
        shownHint = title to text
        step = Step.FAILED
        card.visibility = View.VISIBLE
        spinner.visibility = View.GONE
        aim.visibility = View.GONE
        placedHint.visibility = View.GONE
        actions.visibility = View.GONE
        refreshLightButton()
        hintTitle.text = title
        hintText.text = text ?: ""
        hintText.visibility = if (text.isNullOrBlank()) View.GONE else View.VISIBLE
    }

    private fun fmt(cm: Float) = if (cm >= 100f) cm.roundToInt().toString() else "%.1f".format(cm)
    private fun dp(v: Int) = (v * resources.displayMetrics.density).roundToInt()
}
