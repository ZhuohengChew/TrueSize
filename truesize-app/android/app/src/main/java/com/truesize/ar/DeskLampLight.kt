package com.truesize.ar

import android.animation.ValueAnimator
import com.google.android.filament.MaterialInstance
import io.github.sceneview.loaders.ModelLoader
import io.github.sceneview.node.ModelNode

/** Controls the bulb and the simulated pool of light on the lamp's placement surface. */
internal class DeskLampLight private constructor(
    private val bulb: MaterialInstance,
    private val spill: ModelNode,
    private val spillMaterial: MaterialInstance,
) {
    var isOn = false
        private set
    private var brightness = 0f
    private var fade: ValueAnimator? = null

    init {
        applyBrightness(0f)
    }

    fun toggle() {
        isOn = !isOn
        cancelFade()
        fade = ValueAnimator.ofFloat(brightness, if (isOn) 1f else 0f).apply {
            duration = 350L
            addUpdateListener { applyBrightness(it.animatedValue as Float) }
            start()
        }
    }

    fun cancelFade() {
        fade?.cancel()
        fade = null
    }

    fun detach(loader: ModelLoader) {
        cancelFade()
        spill.parent = null
        loader.destroyModel(spill.model)
    }

    private fun applyBrightness(level: Float) {
        brightness = level
        // Linear RGB from the authored bulb's emission, with its emissive strength applied.
        bulb.setParameter("emissiveFactor", 1.66f * level, 1.16f * level, 0.30f * level)
        spillMaterial.setParameter("baseColorFactor", 1f, 1f, 1f, level)
        spill.isVisible = level > 0f
    }

    companion object {
        fun attach(model: ModelNode, loader: ModelLoader): DeskLampLight? {
            val bulb = model.renderableNodes.firstOrNull { it.name == "desk-lamp_bulb_glow" }
                ?.materialInstances?.singleOrNull() ?: return null
            if (!bulb.material.hasParameter("emissiveFactor")) return null

            val spill = ModelNode(loader.createModelInstance("desk-lamp-spill.glb"), autoAnimate = false).apply {
                isHittable = false
                renderableNodes.forEach { it.isHittable = false }
                isShadowCaster = false
                isShadowReceiver = false
            }
            model.addChildNode(spill)
            return DeskLampLight(bulb, spill, spill.materialInstances.single().single())
        }
    }
}
