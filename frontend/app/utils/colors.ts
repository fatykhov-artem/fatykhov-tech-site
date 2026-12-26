const COLOR_TOKENS: Record<string, string> = {
  'var(--ftui-yellow)': '#ffd66a',
  'var(--ftui-blue)': '#6aabff',
  'var(--ftui-pink)': '#ff6ac3',
}

export function toColorInput(value: string | null | undefined, fallback = '#ffd66a'): string {
  if (!value) {
    return fallback
  }
  if (COLOR_TOKENS[value]) {
    return COLOR_TOKENS[value]
  }
  if (/^#[0-9a-fA-F]{6}$/.test(value)) {
    return value
  }
  if (/^#[0-9a-fA-F]{3}$/.test(value)) {
    const [r, g, b] = value.slice(1)
    return `#${r}${r}${g}${g}${b}${b}`
  }
  return fallback
}
