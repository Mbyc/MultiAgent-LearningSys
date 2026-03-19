/// <reference lib="webworker" />

import { env, pipeline } from '@huggingface/transformers'

declare const self: DedicatedWorkerGlobalScope

env.allowLocalModels = false
env.useBrowserCache = true

type AutomaticSpeechRecognitionPipeline = Awaited<
  ReturnType<typeof pipeline<'automatic-speech-recognition'>>
>

let transcriber: AutomaticSpeechRecognitionPipeline | null = null
let loadingPromise: Promise<AutomaticSpeechRecognitionPipeline> | null = null

async function getTranscriber() {
  if (transcriber) {
    return transcriber
  }

  if (!loadingPromise) {
    self.postMessage({
      type: 'status',
      phase: 'loading-model',
      label: '正在加载本地 Whisper tiny 模型...',
    })

    loadingPromise = pipeline('automatic-speech-recognition', 'onnx-community/whisper-tiny', {
      progress_callback: (progress: unknown) => {
        const progressInfo = progress as {
          file?: string
          progress?: number
        }
        self.postMessage({
          type: 'status',
          phase: 'loading-model',
          label: progressInfo.file
            ? `正在下载 ${progressInfo.file}`
            : '正在准备本地 Whisper...',
          progress: progressInfo.progress ?? null,
        })
      },
    }).then((instance) => {
      transcriber = instance
      self.postMessage({ type: 'ready' })
      return instance
    })
  }

  return loadingPromise
}

self.onmessage = async (event: MessageEvent) => {
  const payload = event.data as
    | { type: 'init' }
    | { type: 'transcribe'; audio: Float32Array }

  try {
    if (payload.type === 'init') {
      await getTranscriber()
      return
    }

    if (payload.type === 'transcribe') {
      const asr = await getTranscriber()
      self.postMessage({
        type: 'status',
        phase: 'transcribing',
        label: '正在使用本地 Whisper 转写...',
      })

      const output = await asr(payload.audio, {
        chunk_length_s: 20,
        stride_length_s: 5,
        return_timestamps: false,
        task: 'transcribe',
      })

      const text = Array.isArray(output)
        ? output.map((item) => item.text ?? '').join(' ')
        : typeof output === 'string'
          ? output
          : String(output.text ?? '')
      self.postMessage({ type: 'result', text })
    }
  } catch (error) {
    self.postMessage({
      type: 'error',
      message: error instanceof Error ? error.message : '本地 Whisper 执行失败。',
    })
  }
}

export {}
