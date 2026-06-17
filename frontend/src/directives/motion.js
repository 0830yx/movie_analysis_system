const revealObservers = new WeakMap()

function markStaggerDone(child) {
  const onEnd = () => {
    child.classList.add('stagger-done')
    child.removeEventListener('animationend', onEnd)
  }
  child.addEventListener('animationend', onEnd)
  // 动画被禁用时 animationend 不触发
  requestAnimationFrame(() => {
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    if (reduced) child.classList.add('stagger-done')
  })
}

function applyStagger(children, base, step) {
  children.forEach((child, i) => {
    child.classList.add('stagger-item')
    child.style.setProperty('--stagger-delay', `${base + i * step}ms`)
    markStaggerDone(child)
  })
}

export function vReveal(el, binding) {
  const delay = binding.value?.delay ?? 0
  const scale = binding.value?.scale ?? false
  let started = false
  el.style.setProperty('--reveal-delay', `${delay}ms`)
  el.classList.add(scale ? 'reveal-scale' : 'reveal')

  const show = () => {
    if (started) return
    started = true
    el.classList.add('is-visible')
  }

  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
    show()
    return
  }

  const observer = new IntersectionObserver(
    ([entry]) => {
      if (entry.isIntersecting) {
        show()
        observer.unobserve(el)
        revealObservers.delete(el)
      }
    },
    { threshold: 0.05, rootMargin: '0px 0px -20px 0px' },
  )
  observer.observe(el)
  revealObservers.set(el, observer)

  requestAnimationFrame(() => {
    if (started) return
    const rect = el.getBoundingClientRect()
    if (rect.top < window.innerHeight && rect.bottom > 0) {
      show()
      observer.unobserve(el)
      revealObservers.delete(el)
    }
  })
}

export function vStagger(el, binding) {
  const base = binding.value?.delay ?? 0
  const step = binding.value?.step ?? 70
  const max = binding.value?.max ?? 24

  const children = Array.from(el.children).slice(0, max)

  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
    children.forEach((c) => c.classList.add('stagger-done'))
    return
  }

  applyStagger(children, base, step)
}

export function vRevealStagger(el, binding) {
  const base = binding.value?.delay ?? 0
  const step = binding.value?.step ?? 45
  const max = binding.value?.max ?? 20
  let started = false

  el.classList.add('reveal')

  const runStagger = () => {
    if (started) return
    started = true
    el.classList.add('is-visible')
    const children = Array.from(el.children).slice(0, max)
    applyStagger(children, base, step)
    const maxDelay = base + Math.max(children.length - 1, 0) * step
    setTimeout(() => {
      children.forEach((child) => child.classList.add('stagger-done'))
    }, maxDelay + 750)
  }

  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
    runStagger()
    return
  }

  const observer = new IntersectionObserver(
    ([entry]) => {
      if (!entry.isIntersecting) return
      runStagger()
      observer.unobserve(el)
    },
    { threshold: 0.05, rootMargin: '0px 0px -20px 0px' },
  )
  observer.observe(el)

  requestAnimationFrame(() => {
    if (started) return
    const rect = el.getBoundingClientRect()
    if (rect.top < window.innerHeight && rect.bottom > 0) {
      runStagger()
      observer.unobserve(el)
    }
  })
}
