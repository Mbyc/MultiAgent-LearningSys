import { useEffect, useMemo, useRef, useState } from 'react'

type RecognitionInstance = {
  continuous: boolean
  interimResults: boolean
  lang: string
  onresult: ((event: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void) | null
  onerror: ((event: { error?: string }) => void) | null
  onend: (() => void) | null
  start: () => void
  stop: () => void
}

type RecognitionConstructor = new () => RecognitionInstance
type VoiceMode = 'browser' | 'local-whisper'

interface Props {
  disabled: boolean
  onTranscript: (text: string) => void
}

function resolveRecognition(): RecognitionConstructor | null {
  const speechWindow = window as Window & {
    SpeechRecognition?: RecognitionConstructor
    webkitSpeechRecognition?: RecognitionConstructor
  }

  return speechWindow.SpeechRecognition ?? speechWindow.webkitSpeechRecognition ?? null
}

async function blobToMonoAudio(blob: Blob) {
  const arrayBuffer = await blob.arrayBuffer()
  const audioContext = new AudioContext()

  try {
    const decoded = await audioContext.decodeAudioData(arrayBuffer.slice(0))
    const offline = new OfflineAudioContext(1, Math.ceil(decoded.duration * 16000), 16000)
    const source = offline.createBufferSource()
    source.buffer = decoded
    source.connect(offline.destination)
    source.start(0)
    const rendered = await offline.startRendering()
    return rendered.getChannelData(0).slice()
  } finally {
    await audioContext.close()
  }
}

export default function VoiceInput({ disabled, onTranscript }: Props) {
  const browserRecognition = useMemo(() => resolveRecognition(), [])
  const localWhisperAvailable =
    typeof Worker !== 'undefined' &&
    typeof MediaRecorder !== 'undefined' &&
    !!navigator.mediaDevices?.getUserMedia

  const [mode, setMode] = useState<VoiceMode>(browserRecognition ? 'browser' : 'local-whisper')
  const [isListening, setIsListening] = useState(false)
  const [statusLabel, setStatusLabel] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [whisperReady, setWhisperReady] = useState(false)

  const recognitionRef = useRef<RecognitionInstance | null>(null)
  const workerRef = useRef<Worker | null>(null)
  const mediaRecorderRef = useRef<MediaRecorder | null>(null)
  const mediaStreamRef = useRef<MediaStream | null>(null)
  const audioChunksRef = useRef<Blob[]>([])

  useEffect(() => {
    if (mode !== 'local-whisper' || !localWhisperAvailable || workerRef.current) {
      return
    }

    const worker = new Worker(new URL('../../workers/whisperWorker.ts', import.meta.url), {
      type: 'module',
    })

    worker.onmessage = (event: MessageEvent) => {
      const payload = event.data as
        | { type: 'status'; label?: string }
        | { type: 'ready' }
        | { type: 'result'; text: string }
        | { type: 'error'; message: string }

      if (payload.type === 'status') {
        setStatusLabel(payload.label ?? '正在处理音频...')
        return
      }

      if (payload.type === 'ready') {
        setWhisperReady(true)
        setStatusLabel('本地语音转写已就绪。')
        return
      }

      if (payload.type === 'result') {
        setStatusLabel('本地转写完成。')
        if (payload.text.trim()) {
          onTranscript(payload.text.trim())
        }
        return
      }

      setError(payload.message)
      setStatusLabel(null)
    }

    worker.postMessage({ type: 'init' })
    workerRef.current = worker

    return () => {
      worker.terminate()
      workerRef.current = null
    }
  }, [localWhisperAvailable, mode, onTranscript])

  useEffect(() => {
    return () => {
      recognitionRef.current?.stop()
      mediaRecorderRef.current?.stop()
      mediaStreamRef.current?.getTracks().forEach((track) => track.stop())
    }
  }, [])

  async function handleBrowserDictation() {
    if (!browserRecognition) {
      setError('当前浏览器不支持语音识别 API。')
      return
    }

    if (isListening) {
      recognitionRef.current?.stop()
      return
    }

    setError(null)
    setStatusLabel('正在使用浏览器语音识别...')

    const recognition = new browserRecognition()
    recognition.continuous = false
    recognition.interimResults = false
    recognition.lang = navigator.language || 'zh-CN'
    recognition.onresult = (event) => {
      const transcript = Array.from(event.results)
        .map((result) => result[0]?.transcript ?? '')
        .join(' ')
        .trim()

      if (transcript) {
        onTranscript(transcript)
      }
    }
    recognition.onerror = (event) => {
      setError(event.error ?? '浏览器语音识别失败。')
      setIsListening(false)
      setStatusLabel(null)
    }
    recognition.onend = () => {
      setIsListening(false)
      setStatusLabel(null)
      recognitionRef.current = null
    }

    recognitionRef.current = recognition
    setIsListening(true)
    recognition.start()
  }

  async function handleLocalWhisper() {
    if (!localWhisperAvailable) {
      setError('当前浏览器无法使用本地语音转写。')
      return
    }

    if (!workerRef.current) {
      setError('语音转写工作线程仍在加载中。')
      return
    }

    if (isListening) {
      mediaRecorderRef.current?.stop()
      setIsListening(false)
      setStatusLabel('正在准备音频并进行本地转写...')
      return
    }

    try {
      setError(null)
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      mediaStreamRef.current = stream
      audioChunksRef.current = []

      const recorder = new MediaRecorder(stream)
      mediaRecorderRef.current = recorder
      recorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          audioChunksRef.current.push(event.data)
        }
      }
      recorder.onstop = async () => {
        const blob = new Blob(audioChunksRef.current, { type: recorder.mimeType || 'audio/webm' })
        stream.getTracks().forEach((track) => track.stop())
        mediaStreamRef.current = null

        try {
          const audio = await blobToMonoAudio(blob)
          workerRef.current?.postMessage({ type: 'transcribe', audio }, [audio.buffer])
        } catch (nextError) {
          setError(nextError instanceof Error ? nextError.message : '音频解码失败。')
          setStatusLabel(null)
        }
      }

      recorder.start()
      setIsListening(true)
      setStatusLabel('正在使用本地 Whisper 录音...')
    } catch (nextError) {
      setError(nextError instanceof Error ? nextError.message : '麦克风权限获取失败。')
      setStatusLabel(null)
    }
  }

  async function handleClick() {
    if (mode === 'browser') {
      await handleBrowserDictation()
      return
    }

    await handleLocalWhisper()
  }

  return (
    <div className="rounded-[24px] border border-slate-200 bg-white/75 px-4 py-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="text-xs uppercase tracking-[0.22em] text-slate-500">语音输入</div>
          <div className="mt-1 text-sm font-semibold text-slate-900">分层语音方案</div>
        </div>
        <div className="inline-flex rounded-full bg-slate-100 p-1">
          <button
            type="button"
            onClick={() => setMode('browser')}
            disabled={!browserRecognition}
            className={[
              'rounded-full px-3 py-1.5 text-xs font-medium uppercase tracking-[0.18em] transition',
              mode === 'browser'
                ? 'bg-slate-950 text-white'
                : 'text-slate-600 hover:text-slate-900',
              !browserRecognition ? 'cursor-not-allowed opacity-40' : '',
            ].join(' ')}
          >
            浏览器
          </button>
          <button
            type="button"
            onClick={() => setMode('local-whisper')}
            disabled={!localWhisperAvailable}
            className={[
              'rounded-full px-3 py-1.5 text-xs font-medium uppercase tracking-[0.18em] transition',
              mode === 'local-whisper'
                ? 'bg-slate-950 text-white'
                : 'text-slate-600 hover:text-slate-900',
              !localWhisperAvailable ? 'cursor-not-allowed opacity-40' : '',
            ].join(' ')}
          >
            本地转写
          </button>
        </div>
      </div>

      <div className="mt-4 grid gap-3 md:grid-cols-3">
        {[
          {
            label: '浏览器语音',
            value: browserRecognition ? '可用' : '不支持',
          },
          {
            label: '转写工作线程',
            value: localWhisperAvailable ? (whisperReady ? '已就绪' : '加载中') : '不支持',
          },
          {
            label: '当前模式',
            value: mode === 'browser' ? '浏览器识别' : '本地转写',
          },
        ].map((item) => (
          <div key={item.label} className="rounded-2xl bg-slate-50 px-3 py-3">
            <div className="text-[11px] uppercase tracking-[0.2em] text-slate-500">{item.label}</div>
            <div className="mt-2 text-sm font-semibold text-slate-900">{item.value}</div>
          </div>
        ))}
      </div>

      <div className="mt-4 flex flex-wrap items-center gap-3">
        <button
          type="button"
          onClick={() => {
            void handleClick()
          }}
          disabled={disabled}
          className="rounded-full bg-white px-4 py-2 text-sm font-medium text-slate-700 shadow-sm transition hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {isListening ? '停止录音' : mode === 'browser' ? '使用浏览器听写' : '使用本地转写录音'}
        </button>
        {statusLabel ? (
          <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-medium text-slate-700">
            {statusLabel}
          </span>
        ) : null}
      </div>

      {mode === 'local-whisper' ? (
        <p className="mt-3 text-xs leading-6 text-slate-500">
          首次使用会下载浏览器侧语音模型，并在工作线程中运行，避免阻塞主线程。
        </p>
      ) : null}

      {error ? (
        <div className="mt-3 rounded-2xl border border-rose-200 bg-rose-50 px-3 py-3 text-sm text-rose-700">
          {error}
        </div>
      ) : null}
    </div>
  )
}
