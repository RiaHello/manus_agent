type JsonValue = null | boolean | number | string | JsonValue[] | { [key: string]: JsonValue }

export function formatReadableData(data: unknown): string {
  return JSON.stringify(normalizeNestedJson(data), null, 2)
}

export function normalizeNestedJson(data: unknown): JsonValue {
  if (typeof data === 'string') {
    const parsed = tryParseJson(data)
    return parsed === null ? normalizeEscapedText(data) : normalizeNestedJson(parsed)
  }

  if (Array.isArray(data)) {
    return data.map((item) => normalizeNestedJson(item))
  }

  if (isRecord(data)) {
    return Object.fromEntries(
      Object.entries(data).map(([key, value]) => [key, normalizeNestedJson(value)])
    )
  }

  if (data === null || typeof data === 'boolean' || typeof data === 'number') {
    return data
  }

  return String(data)
}

function normalizeEscapedText(value: string): string {
  if (!value.includes('\\n') && !value.includes('\\"')) {
    return value
  }

  return value.replaceAll('\\n', '\n').replaceAll('\\"', '"')
}

function tryParseJson(value: string): unknown | null {
  const trimmed = value.trim()
  if (!trimmed) {
    return null
  }
  if (!trimmed.startsWith('{') && !trimmed.startsWith('[')) {
    return null
  }
  try {
    return JSON.parse(trimmed) as unknown
  } catch {
    return null
  }
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}
