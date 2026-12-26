export function startLineAnimation(canvas: HTMLCanvasElement): () => void {
  const context = canvas.getContext('2d', { alpha: true })
  if (!context) {
    return () => {}
  }
  const ctx: CanvasRenderingContext2D = context

  const motion = matchMedia('(prefers-reduced-motion: reduce)')
  let width = 0
  let height = 0
  let frame = 0
  let lastPaint = -Infinity
  let elapsed = 0
  let lastTime: number | null = null
  let inView = true
  const tau = Math.PI * 2

  function paint(time: number): void {
    ctx.clearRect(0, 0, width, height)
    const narrow = width < 600
    const count = narrow ? 24 : 40
    const steps = narrow ? 48 : 76
    const t = time * 0.00029
    const shine = 0.5 + 0.36 * Math.sin(t * 0.6)
    const gradient = ctx.createLinearGradient(-width * 0.1, 0, width * 1.1, height * 0.35)

    gradient.addColorStop(0, 'rgba(63,73,82,.12)')
    gradient.addColorStop(Math.max(0.01, shine - 0.13), 'rgba(98,109,118,.35)')
    gradient.addColorStop(shine, 'rgba(221,222,215,.72)')
    gradient.addColorStop(Math.min(0.99, shine + 0.13), 'rgba(116,125,133,.35)')
    gradient.addColorStop(1, 'rgba(62,71,79,.16)')

    ctx.lineWidth = narrow ? 0.75 : 1
    ctx.lineJoin = 'round'
    ctx.lineCap = 'round'

    for (let i = 0; i < count; i++) {
      const q = i / (count - 1)
      const offset = q - 0.5
      ctx.beginPath()

      for (let j = 0; j <= steps; j++) {
        const u = (j / steps) * 1.3 - 0.15
        const x = u * width
        const center = 0.48 + 0.20 * Math.sin(tau * (u * 0.87 - 0.1) + t * 0.7) + 0.095 * Math.sin(tau * (u * 1.48 + 0.14) - t * 0.55)
        const fan = 0.13 + 0.33 * (0.5 + 0.5 * Math.cos(tau * (u * 0.72 + 0.12) - t * 0.65))
        const wave = 0.065 * Math.sin(tau * (u * 1.1 + q * 0.53) + t * 0.5)
        const y = (center + offset * fan + wave) * height

        if (j === 0) {
          ctx.moveTo(x, y)
        } else {
          ctx.lineTo(x, y)
        }
      }

      ctx.strokeStyle = gradient
      ctx.globalAlpha = 0.44 + 0.45 * Math.sin(Math.PI * q)

      if (i === Math.round(count * 0.71)) {
        ctx.strokeStyle = 'rgba(255,214,106,.62)'
        ctx.globalAlpha = 0.85 + 0.1 * Math.sin(t)
      }

      ctx.stroke()
    }

    ctx.globalAlpha = 1
  }

  function resize(): void {
    const rect = canvas.getBoundingClientRect()
    width = Math.max(1, rect.width)
    height = Math.max(1, rect.height)

    const scale = Math.min(devicePixelRatio || 1, 1.5, Math.sqrt(2e6 / (width * height)))
    canvas.width = Math.max(1, Math.round(width * scale))
    canvas.height = Math.max(1, Math.round(height * scale))
    ctx.setTransform(canvas.width / width, 0, 0, canvas.height / height, 0, 0)
    paint(motion.matches ? 0 : elapsed)
  }

  function shouldRun(): boolean {
    return !motion.matches && !document.hidden && inView
  }

  function tick(now: number): void {
    frame = 0
    if (!shouldRun()) {
      lastTime = null
      return
    }

    if (lastTime !== null) {
      elapsed += Math.min(now - lastTime, 100)
    }
    lastTime = now

    if (now - lastPaint >= 1000 / 30 - 1) {
      paint(elapsed)
      lastPaint = now
    }

    frame = requestAnimationFrame(tick)
  }

  function sync(): void {
    if (!shouldRun()) {
      if (frame) {
        cancelAnimationFrame(frame)
      }
      frame = 0
      lastTime = null
      if (motion.matches) {
        paint(0)
      }
    } else if (!frame) {
      lastTime = null
      lastPaint = -Infinity
      frame = requestAnimationFrame(tick)
    }
  }

  const resizeObserver = 'ResizeObserver' in window ? new ResizeObserver(resize) : null
  if (resizeObserver) {
    resizeObserver.observe(canvas)
  } else {
    window.addEventListener('resize', resize, { passive: true })
  }

  const intersectionObserver = 'IntersectionObserver' in window
    ? new IntersectionObserver((entries) => {
        inView = entries[0]?.isIntersecting ?? false
        sync()
      }, { threshold: 0 })
    : null
  if (intersectionObserver) {
    intersectionObserver.observe(canvas)
  }

  document.addEventListener('visibilitychange', sync)

  const onMotionChange = (): void => {
    sync()
  }

  if (typeof motion.addEventListener === 'function') {
    motion.addEventListener('change', onMotionChange)
  } else {
    motion.addListener(onMotionChange)
  }

  resize()
  sync()

  return () => {
    if (frame) {
      cancelAnimationFrame(frame)
    }
    frame = 0
    resizeObserver?.disconnect()
    intersectionObserver?.disconnect()
    if (!resizeObserver) {
      window.removeEventListener('resize', resize)
    }
    document.removeEventListener('visibilitychange', sync)
    if (typeof motion.removeEventListener === 'function') {
      motion.removeEventListener('change', onMotionChange)
    } else {
      motion.removeListener(onMotionChange)
    }
  }
}
