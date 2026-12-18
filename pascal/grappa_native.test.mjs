import assert from 'node:assert/strict'
import test from 'node:test'
import { allowsNative, renderDimensions, segmentedTitleControls } from '../launcher/.grappa/src/controls.ts'
import { runtimePlan } from '../launcher/.grappa/src/runtimePlan.ts'
import { hideRtx } from '../launcher/.grappa/src/pascal.ts'

test('Pascal controls keep Reflex and omit RTX even before GPU discovery', () => {
  for (const key of ['dlssPreset','dlssInt8','ray_reconstruction','frame_warp','frame_warp_reach',
    'neural_rendering','rt_local_shadows','bvh_quality','useMfgUnlocker','mfgUnlocker','upscaler_sharpener'])
    assert.ok(hideRtx(key), key)
  for (const key of ['reflex','foliage','heat_haze','upscaler_sharpening']) assert.ok(!hideRtx(key))
  for (const key of ['upscaler','frame_generator'])
    assert.ok(!segmentedTitleControls[key].some(o => o.value === 'dlss'))
  assert.deepEqual(segmentedTitleControls.reflex.map(o => [o.label,o.value]),
    [['Off','off'],['Standard','on'],['Boost','boost']])
  assert.ok(segmentedTitleControls.reflex[1].matches.includes('default'))
})

test('Pascal runtime list omits RTX packages even for a legacy DLSS config', () => {
  const packages = ['sdl','agility','fsr','xess','dlss','dlss-rr','dlss-int8','streamline','mfg'].map(id => ({id}))
  const plan = runtimePlan(packages, undefined, {upscaler:'dlss',generator:'dlss',generation:'2x'})
  assert.deepEqual(plan.recommended.map(p => p.id), ['sdl','agility','fsr'])
  assert.deepEqual(plan.optional.map(p => p.id), ['xess'])
})

test('Series S FSR Native follows the render pool allowlist and 16 pixel grid', () => {
  for (const [resolution, expected] of [['1920x1080','1920×1072'],['2560x1440','2560×1440'],['1280x720','1280×720']]) {
    assert.ok(allowsNative('series-s', resolution, 'fsr', true))
    assert.equal(renderDimensions('series-s', resolution, 'native', 'fsr', true), expected)
  }
  assert.equal(renderDimensions('series-s','1920x1080','quality','fsr',true),'1280×720')
  assert.equal(renderDimensions('series-s','3840x2160','native','fsr',true),'2560×1440')
  assert.equal(allowsNative('series-s','1920x1080','xess',true),false)
  assert.equal(allowsNative('series-s','1920x1080','off',true),false)
})

test('MVFG is selectable with every supported multiplier', () => {
  assert.ok(segmentedTitleControls.frame_generator.some(o => o.value === 'mvfg'))
  for (const value of ['2x','3x','4x']) {
    assert.ok(segmentedTitleControls.frame_generation.some(o => o.value === value && !o.disabled))
  }
})
