import * as THREE from 'three'
import { disposeCampusModel } from '../models/loadCampusModel.ts'
import { calculateMovement, type MovementInput } from './movement.ts'

// Campus travel speeds; animation playback follows the actual displacement below.
const PLAYER_SPEED = 3
const RUN_SPEED = 6.5
const CLIPS = ['idle', 'walk', 'run', 'jump'] as const
export type PlayerAnimation = typeof CLIPS[number]

export class Player {
  readonly object = new THREE.Group()
  private running = false
  private enabled = true
  private inputPaused = false
  private avatar?: THREE.Group
  private mixer?: THREE.AnimationMixer
  private readonly actions = new Map<PlayerAnimation, THREE.AnimationAction>()
  private activeAction?: THREE.AnimationAction
  private activeName: PlayerAnimation = 'idle'
  private jumpQueued = false
  private spaceHeld = false
  private moving = false

  get animationState(): PlayerAnimation { return this.activeName }

  private readonly input: MovementInput = {
    forward: false,
    backward: false,
    left: false,
    right: false,
  }

  constructor() {
    this.object.name = 'Campus_Player'
    window.addEventListener('keydown', this.handleKeyDown)
    window.addEventListener('keyup', this.handleKeyUp)
    window.addEventListener('blur', this.resetInput)
  }

  setAvatar(root: THREE.Group, clips: THREE.AnimationClip[]): void {
    if (this.avatar) throw new Error('玩家角色已经载入')
    const byName = new Map(clips.map(clip => [clip.name, clip]))
    if (CLIPS.some(name => !byName.has(name))) throw new Error('角色缺少待机、行走、跑步或跳跃动作')
    let skinnedMeshes = 0
    root.traverse(object => {
      if (object instanceof THREE.SkinnedMesh) {
        skinnedMeshes++
        object.castShadow = true
        object.frustumCulled = false
      }
    })
    if (!skinnedMeshes) throw new Error('角色模型没有可用的骨骼蒙皮')
    this.avatar = root
    root.name = 'CampusBoy_V2_Animated'
    this.object.add(root)
    this.mixer = new THREE.AnimationMixer(root)
    for (const name of CLIPS) this.actions.set(name, this.mixer.clipAction(byName.get(name)!))
    this.mixer.addEventListener('finished', event => {
      if (event.action === this.actions.get('jump')) this.play(this.locomotionState())
    })
    this.play('idle')
    this.mixer.update(0)
  }

  update(deltaSeconds: number, camera: THREE.Camera, allowMove: (from: THREE.Vector3, to: THREE.Vector3) => boolean = () => true): THREE.Vector3 {
    if (!this.enabled || this.inputPaused) {
      this.mixer?.update(deltaSeconds)
      return new THREE.Vector3()
    }
    const displacement = calculateMovement(camera, this.input).multiplyScalar(
      (this.running ? RUN_SPEED : PLAYER_SPEED) * deltaSeconds,
    )

    if (displacement.lengthSq() > 0) {
      const destination = this.object.position.clone().add(displacement)
      if (!allowMove(this.object.position, destination)) {
        // Try each axis independently so walls feel solid without snagging diagonal input.
        const slideX = this.object.position.clone().add(new THREE.Vector3(displacement.x, 0, 0))
        const slideZ = this.object.position.clone().add(new THREE.Vector3(0, 0, displacement.z))
        if (Math.abs(displacement.x) > 0.00001 && allowMove(this.object.position, slideX)) destination.copy(slideX)
        else if (Math.abs(displacement.z) > 0.00001 && allowMove(this.object.position, slideZ)) destination.copy(slideZ)
        else destination.copy(this.object.position)
      }
      displacement.copy(destination).sub(this.object.position)
      this.object.position.copy(destination)
      if (Math.hypot(displacement.x, displacement.z) > 0.000001) this.object.rotation.y = Math.atan2(displacement.x, displacement.z)
    }

    this.moving = Math.hypot(displacement.x, displacement.z) > 0.000001
    if (this.jumpQueued) {
      this.jumpQueued = false
      if (this.activeName !== 'jump') this.play('jump')
    }
    if (this.activeName !== 'jump') {
      this.play(this.locomotionState())
      if (this.moving && deltaSeconds > 0) {
        const speed = Math.hypot(displacement.x, displacement.z) / deltaSeconds
        this.activeAction?.setEffectiveTimeScale(speed / (this.running ? 1.4 : 0.6))
      }
    }
    // The jump clip already lifts its visual Root bone. The collision/camera
    // anchor stays on the sampled ground, so jumping cannot bypass lake/wall checks.
    this.mixer?.update(deltaSeconds)

    return displacement
  }

  getCameraTarget(target: THREE.Vector3): THREE.Vector3 {
    target.copy(this.object.position)
    target.y += 1.2
    return target
  }

  setEnabled(enabled: boolean): void {
    this.enabled = enabled
    this.resetInput()
    this.moving = false
    this.mixer?.stopAllAction()
    this.activeAction = undefined
    this.play('idle')
    this.mixer?.update(0)
  }

  setInputPaused(paused: boolean): void {
    if (this.inputPaused === paused) return
    this.inputPaused = paused
    this.resetInput()
    this.moving = false
    if (paused) this.play('idle')
  }

  dispose(): void {
    this.mixer?.stopAllAction()
    if (this.avatar) this.mixer?.uncacheRoot(this.avatar)
    const skeletons = new Set<THREE.Skeleton>()
    this.object.traverse(object => {
      if (object instanceof THREE.SkinnedMesh) skeletons.add(object.skeleton)
    })
    skeletons.forEach(skeleton => skeleton.dispose())
    disposeCampusModel(this.object)
    this.object.clear()
    window.removeEventListener('keydown', this.handleKeyDown)
    window.removeEventListener('keyup', this.handleKeyUp)
    window.removeEventListener('blur', this.resetInput)
  }

  private locomotionState(): PlayerAnimation {
    return this.moving ? this.running ? 'run' : 'walk' : 'idle'
  }

  private play(name: PlayerAnimation): void {
    const next = this.actions.get(name)
    if (!next || next === this.activeAction) return
    const previous = this.activeAction
    next.reset().setEffectiveWeight(1).setEffectiveTimeScale(name === 'walk' || name === 'run' ? 2 : 1)
    next.setLoop(name === 'jump' ? THREE.LoopOnce : THREE.LoopRepeat, name === 'jump' ? 1 : Infinity)
    next.clampWhenFinished = name === 'jump'
    next.play()
    if (previous) next.crossFadeFrom(previous, name === 'jump' ? 0.08 : 0.14, false)
    this.activeAction = next
    this.activeName = name
  }

  private readonly handleKeyDown = (event: KeyboardEvent): void => {
    if (!this.enabled || this.inputPaused || this.isTypingTarget(event.target)) {
      return
    }

    if (event.code === 'Space') {
      const target = event.target as HTMLElement | null
      if (target?.tagName === 'BUTTON' || target?.tagName === 'A') return
      if (!event.repeat && !this.spaceHeld && this.activeName !== 'jump') this.jumpQueued = true
      this.spaceHeld = true
      event.preventDefault()
    } else if (this.setInput(event.code, true)) {
      event.preventDefault()
    }
  }

  private readonly handleKeyUp = (event: KeyboardEvent): void => {
    if (event.code === 'Space') {
      this.spaceHeld = false
      return
    }
    if (this.setInput(event.code, false) && this.enabled && !this.inputPaused && !this.isTypingTarget(event.target)) {
      event.preventDefault()
    }
  }

  private readonly resetInput = (): void => {
    this.input.forward = false
    this.input.backward = false
    this.input.left = false
    this.input.right = false
    this.running = false
    this.jumpQueued = false
    this.spaceHeld = false
  }

  private setInput(code: string, pressed: boolean): boolean {
    switch (code) {
      case 'ShiftLeft':
      case 'ShiftRight':
        this.running = pressed
        return true
      case 'KeyW':
        this.input.forward = pressed
        return true
      case 'KeyS':
        this.input.backward = pressed
        return true
      case 'KeyA':
        this.input.left = pressed
        return true
      case 'KeyD':
        this.input.right = pressed
        return true
      default:
        return false
    }
  }

  private isTypingTarget(target: EventTarget | null): boolean {
    const element = target as HTMLElement | null
    const tagName = element?.tagName

    return (
      element?.isContentEditable === true ||
      tagName === 'INPUT' ||
      tagName === 'TEXTAREA' ||
      tagName === 'SELECT'
    )
  }
}
