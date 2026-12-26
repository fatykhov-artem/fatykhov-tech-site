<script setup lang="ts">
import {
  computed,
  nextTick,
  onBeforeUnmount,
  onMounted,
  ref,
  useId,
  useTemplateRef,
  type ComponentPublicInstance,
} from 'vue'
import type { AuthRequestResponse, AuthSuccess } from '#shared/types/admin'
import { AdminApiError } from '~/utils/adminApi'
import { startLineAnimation } from '~/utils/lineBackground'

const props = defineProps<{
  requestCode: (resend: boolean) => Promise<AuthRequestResponse>
  verifyCode: (code: string) => Promise<AuthSuccess>
}>()

const emit = defineEmits<{
  authenticated: [result: AuthSuccess]
}>()

const CODE_LENGTH = 5

const canvas = useTemplateRef<HTMLCanvasElement>('wavesCanvas')
const inputRefs = ref<HTMLInputElement[]>([])
const values = ref<string[]>(Array.from({ length: CODE_LENGTH }, () => ''))
const feedbackId = useId()

const busy = ref(false)
const feedback = ref('')
const feedbackState = ref<'' | 'error' | 'ok'>('')
const codeActive = ref(false)
const codeExpired = ref(false)
const needsNewCode = ref(false)
const codeSecondsLeft = ref(0)
const cooldownSecondsLeft = ref(0)

let stopWaves: (() => void) | undefined
let timerId: ReturnType<typeof setInterval> | null = null
let successTimer: ReturnType<typeof setTimeout> | null = null
let disposed = false

const inputsDisabled = computed(() =>
  busy.value || codeExpired.value || needsNewCode.value || !codeActive.value,
)
const resendDisabled = computed(() => busy.value || cooldownSecondsLeft.value > 0)
const verifyDisabled = computed(() => busy.value || inputsDisabled.value)
const hasError = computed(() => feedbackState.value === 'error')

const timerText = computed(() => {
  if (codeActive.value && codeSecondsLeft.value > 0) {
    let text = `Код действует ещё ${formatTime(codeSecondsLeft.value)}`
    if (cooldownSecondsLeft.value > 0) {
      text += ` · повторно через ${formatTime(cooldownSecondsLeft.value)}`
    }
    return text
  }
  if (cooldownSecondsLeft.value > 0) {
    return `Повторная отправка через ${formatTime(cooldownSecondsLeft.value)}`
  }
  if (codeExpired.value) {
    return 'Срок действия кода истёк'
  }
  return 'Ожидание кода'
})

function formatTime(totalSeconds: number): string {
  const seconds = Math.max(0, totalSeconds)
  const minutes = Math.floor(seconds / 60)
  const rest = seconds % 60
  return `${String(minutes).padStart(2, '0')}:${String(rest).padStart(2, '0')}`
}

function setFeedback(text: string, state: '' | 'error' | 'ok' = ''): void {
  feedback.value = text
  feedbackState.value = state
}

function stopTimer(): void {
  if (timerId !== null) {
    clearInterval(timerId)
    timerId = null
  }
}

function startTimer(): void {
  stopTimer()
  timerId = setInterval(() => {
    if (cooldownSecondsLeft.value > 0) {
      cooldownSecondsLeft.value -= 1
    }
    if (codeSecondsLeft.value > 0) {
      codeSecondsLeft.value -= 1
      if (codeSecondsLeft.value === 0 && codeActive.value) {
        codeActive.value = false
        codeExpired.value = true
        needsNewCode.value = true
        clearInputs(false)
        if (!busy.value) {
          setFeedback('Срок действия кода истёк. Отправьте код повторно.', 'error')
        }
      }
    }
    if (cooldownSecondsLeft.value === 0 && codeSecondsLeft.value === 0) {
      stopTimer()
    }
  }, 1000)
}

function applyRequestResult(result: AuthRequestResponse, resend: boolean): void {
  codeSecondsLeft.value = result.expiresIn
  cooldownSecondsLeft.value = result.retryAfter
  codeActive.value = result.expiresIn > 0
  codeExpired.value = false
  needsNewCode.value = false
  startTimer()
  if (resend) {
    setFeedback('Повторный код отправлен', 'ok')
  } else if (result.status === 'sent') {
    setFeedback('Код отправлен', 'ok')
  } else {
    setFeedback('')
  }
}

function setInputRef(el: Element | ComponentPublicInstance | null, index: number): void {
  if (el instanceof HTMLInputElement) {
    inputRefs.value[index] = el
  }
}

function focusInput(index: number): void {
  void nextTick(() => {
    const input = inputRefs.value[index]
    input?.focus()
    input?.select()
  })
}

function clearInputs(focusFirst = true): void {
  values.value = Array.from({ length: CODE_LENGTH }, () => '')
  if (focusFirst) {
    focusInput(0)
  }
}

function setBusy(value: boolean): void {
  busy.value = value
}

function fill(index: number, rawValue: string): void {
  if (busy.value || inputsDisabled.value) {
    return
  }
  setFeedback('')
  const digits = rawValue.replace(/\D/g, '').slice(0, CODE_LENGTH - index)
  const next = [...values.value]
  next[index] = ''
  for (let offset = 0; offset < digits.length; offset += 1) {
    next[index + offset] = digits[offset] ?? ''
  }
  values.value = next
  const nextIndex = Math.min(index + digits.length, CODE_LENGTH - 1)
  focusInput(nextIndex)
  if (next.every(value => value.length === 1)) {
    void submitCode()
  }
}

function onInput(index: number, event: Event): void {
  const target = event.target as HTMLInputElement
  fill(index, target.value)
}

function onPaste(index: number, event: ClipboardEvent): void {
  event.preventDefault()
  if (busy.value || inputsDisabled.value) {
    return
  }
  const text = event.clipboardData?.getData('text') ?? ''
  const digits = text.replace(/\D/g, '')
  fill(digits.length >= CODE_LENGTH ? 0 : index, digits)
}

function onKeydown(index: number, event: KeyboardEvent): void {
  if (busy.value) {
    return
  }
  if (event.key === 'Backspace' && !values.value[index] && index > 0) {
    event.preventDefault()
    const next = [...values.value]
    next[index - 1] = ''
    values.value = next
    setFeedback('')
    focusInput(index - 1)
    return
  }
  if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') {
    event.preventDefault()
    const targetIndex = index + (event.key === 'ArrowLeft' ? -1 : 1)
    if (targetIndex >= 0 && targetIndex < CODE_LENGTH) {
      focusInput(targetIndex)
    }
  }
}

function onFocus(index: number): void {
  inputRefs.value[index]?.select()
}

function onClick(index: number): void {
  inputRefs.value[index]?.select()
}

function handleRequestError(error: unknown): void {
  if (!(error instanceof AdminApiError)) {
    setFeedback('Не удалось выполнить запрос. Попробуйте ещё раз.', 'error')
    return
  }

  if (typeof error.retryAfter === 'number' && error.retryAfter > 0) {
    cooldownSecondsLeft.value = Math.max(cooldownSecondsLeft.value, error.retryAfter)
    startTimer()
  }

  switch (error.code) {
    case 'rate_limited':
      setFeedback(
        `Код можно отправить повторно через ${formatTime(cooldownSecondsLeft.value)}.`,
        'error',
      )
      break
    case 'telegram_error':
      setFeedback('Не удалось отправить код в Telegram. Попробуйте позже.', 'error')
      break
    case 'telegram_not_configured':
      setFeedback('Отправка кода в Telegram не настроена. Проверьте конфигурацию backend.', 'error')
      break
    default:
      setFeedback('Не удалось отправить код. Попробуйте ещё раз.', 'error')
  }
}

function handleVerifyError(error: unknown): void {
  if (!(error instanceof AdminApiError)) {
    setFeedback('Не удалось проверить код. Попробуйте ещё раз.', 'error')
    return
  }

  switch (error.code) {
    case 'invalid_code':
      if (typeof error.attemptsLeft === 'number' && error.attemptsLeft > 0) {
        setFeedback(`Неверный код. Осталось попыток: ${error.attemptsLeft}`, 'error')
      } else {
        setFeedback('Неверный код', 'error')
      }
      clearInputs()
      break
    case 'code_expired':
      codeActive.value = false
      codeExpired.value = true
      needsNewCode.value = true
      clearInputs(false)
      setFeedback('Срок действия кода истёк. Отправьте код повторно.', 'error')
      break
    case 'too_many_attempts':
      codeActive.value = false
      needsNewCode.value = true
      clearInputs(false)
      setFeedback('Превышено количество попыток. Отправьте код повторно.', 'error')
      break
    case 'invalid_request':
      codeActive.value = false
      needsNewCode.value = true
      clearInputs(false)
      setFeedback('Код недействителен. Запросите новый код.', 'error')
      break
    case 'telegram_not_configured':
      setFeedback('Отправка кода в Telegram не настроена. Проверьте конфигурацию backend.', 'error')
      break
    default:
      setFeedback('Не удалось проверить код. Попробуйте ещё раз.', 'error')
  }
}

async function submitCode(): Promise<void> {
  if (busy.value) {
    return
  }
  if (!codeActive.value || codeExpired.value || needsNewCode.value) {
    setFeedback('Запросите новый код.', 'error')
    return
  }

  const code = values.value.join('')
  if (code.length !== CODE_LENGTH || !/^\d{5}$/.test(code)) {
    setFeedback('Введите все пять цифр', 'error')
    const emptyIndex = values.value.findIndex(value => !value)
    focusInput(emptyIndex === -1 ? 0 : emptyIndex)
    return
  }

  setBusy(true)
  setFeedback('Проверяем код…')

  try {
    const result = await props.verifyCode(code)
    if (disposed) {
      return
    }
    codeActive.value = false
    stopTimer()
    setFeedback('Код подтверждён', 'ok')
    successTimer = setTimeout(() => {
      if (!disposed) {
        emit('authenticated', result)
      }
    }, 500)
  } catch (error) {
    if (disposed) {
      return
    }
    setBusy(false)
    handleVerifyError(error)
  }
}

async function handleRequest(resend: boolean): Promise<void> {
  if (busy.value) {
    return
  }
  if (resend && cooldownSecondsLeft.value > 0) {
    return
  }

  setBusy(true)
  clearInputs(false)
  setFeedback('Отправляем код…')

  try {
    const result = await props.requestCode(resend)
    if (disposed) {
      return
    }
    applyRequestResult(result, resend)
    setBusy(false)
    focusInput(0)
  } catch (error) {
    if (disposed) {
      return
    }
    handleRequestError(error)
    setBusy(false)
  }
}

function handleResend(): void {
  void handleRequest(true)
}

onMounted(() => {
  if (canvas.value) {
    stopWaves = startLineAnimation(canvas.value)
  }
  void handleRequest(false)
})

onBeforeUnmount(() => {
  disposed = true
  stopWaves?.()
  stopWaves = undefined
  stopTimer()
  if (successTimer !== null) {
    clearTimeout(successTimer)
    successTimer = null
  }
})
</script>

<template>
  <section data-part="login">
    <canvas ref="wavesCanvas" aria-hidden="true" />
    <form data-part="otp" novalidate @submit.prevent="submitCode">
      <div class="lock"><i /></div>
      <h1>Вход в панель <br>администратора</h1>
      <p data-part="hint">Мы отправили код авторизации в Telegram</p>
      <div
        data-part="digits"
        role="group"
        aria-label="Код подтверждения"
        :class="{ bad: hasError }"
      >
        <input
          v-for="(_, index) in values"
          :key="index"
          :ref="(el) => setInputRef(el, index)"
          :value="values[index]"
          type="password"
          inputmode="numeric"
          :autocomplete="index === 0 ? 'one-time-code' : 'off'"
          :aria-label="`Цифра ${index + 1} из 5`"
          :aria-describedby="feedbackId"
          :aria-invalid="hasError"
          :readonly="inputsDisabled"
          @input="onInput(index, $event)"
          @paste="onPaste(index, $event)"
          @keydown="onKeydown(index, $event)"
          @focus="onFocus(index)"
          @click="onClick(index)"
        >
      </div>
      <div
        :id="feedbackId"
        data-part="feedback"
        role="status"
        :class="feedbackState"
        aria-live="polite"
      >
        {{ feedback }}
      </div>
      <p data-part="timer" class="timer" aria-live="polite">
        {{ timerText }}
      </p>
      <div class="actions">
        <button
          type="button"
          data-part="again"
          :disabled="resendDisabled"
          @click="handleResend"
        >
          Отправить код повторно
        </button>
        <button
          type="submit"
          class="gold"
          data-part="verify"
          :disabled="verifyDisabled"
        >
          Подтвердить
        </button>
      </div>
    </form>
  </section>
</template>
