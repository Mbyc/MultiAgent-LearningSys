import { useMemo, useState } from 'react'
import { useShallow } from 'zustand/react/shallow'

import type { TestLlmConnectionResponse } from '@/lib/api-types'
import { requestJsonWithAuth } from '@/lib/api-client'
import { buildLlmHeaders, defaultRuntimeLlmSettings, useSettingsStore } from '@/stores/settingsStore'

type RuntimeSettingsForm = typeof defaultRuntimeLlmSettings

export default function SettingsPage() {
  const persistedSettings = useSettingsStore(
    useShallow((state) => ({
      apiKey: state.apiKey,
      baseUrl: state.baseUrl,
      plannerModel: state.plannerModel,
      searcherModel: state.searcherModel,
      researcherModel: state.researcherModel,
      teacherModel: state.teacherModel,
      judgeModel: state.judgeModel,
    })),
  )
  const replaceSettings = useSettingsStore((state) => state.replaceSettings)
  const resetSettings = useSettingsStore((state) => state.resetSettings)

  const [form, setForm] = useState<RuntimeSettingsForm>(persistedSettings)
  const [status, setStatus] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [isTesting, setIsTesting] = useState(false)

  const fields = useMemo(
    () => [
      { key: 'apiKey', label: 'API Key', placeholder: 'sk-xxx' },
      { key: 'baseUrl', label: 'Base URL', placeholder: 'https://once.novai.su/v1' },
      { key: 'plannerModel', label: '规划模型', placeholder: 'gpt-4o' },
      { key: 'searcherModel', label: '检索模型', placeholder: 'gpt-4o-mini' },
      { key: 'researcherModel', label: '研究模型', placeholder: 'gpt-4o-mini' },
      { key: 'teacherModel', label: '导师模型', placeholder: 'gpt-4o' },
      { key: 'judgeModel', label: '评估模型', placeholder: 'gpt-4o' },
    ] as const,
    [],
  )

  function updateField(key: keyof RuntimeSettingsForm, value: string) {
    setForm((current) => ({ ...current, [key]: value }))
  }

  function handleSave() {
    replaceSettings(form)
    setStatus('设置已保存，之后发起研究和费曼会话会自动带上这些模型参数。')
    setError(null)
  }

  function handleReset() {
    resetSettings()
    setForm(defaultRuntimeLlmSettings)
    setStatus('已恢复为本地默认值。')
    setError(null)
  }

  async function handleTest() {
    setIsTesting(true)
    setStatus(null)
    setError(null)

    try {
      const payload = await requestJsonWithAuth<TestLlmConnectionResponse>('/api/settings/test-llm', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...buildLlmHeaders(form),
        },
      })
      setStatus(
        `连接成功。当前测试模型：${payload.model}${
          payload.resolved_api_base ? `，Base URL：${payload.resolved_api_base}` : ''
        }。模型回复：${payload.message}`,
      )
    } catch (nextError) {
      setError(nextError instanceof Error ? nextError.message : '模型连接测试失败。')
    } finally {
      setIsTesting(false)
    }
  }

  return (
    <div className="grid gap-4 xl:grid-cols-[0.95fr_1.05fr]">
      <article className="glass-panel rounded-[28px] p-6">
        <p className="text-xs uppercase tracking-[0.3em] text-slate-500">运行时模型设置</p>
        <h3 className="mt-2 text-2xl font-semibold text-slate-950">在页面里配置大模型</h3>
        <p className="mt-3 text-sm leading-7 text-slate-600">
          这里的设置只保存在当前浏览器。本次保存后，研究与费曼接口会自动携带这些参数，不需要再去改后端
          <code className="mx-1 rounded bg-slate-100 px-1.5 py-0.5">.env</code>。
        </p>

        <div className="mt-6 space-y-4">
          {fields.map((field) => (
            <label key={field.key} className="block">
              <span className="mb-2 block text-sm font-medium text-slate-700">{field.label}</span>
              <input
                type={field.key === 'apiKey' ? 'password' : 'text'}
                value={form[field.key]}
                onChange={(event) => updateField(field.key, event.target.value)}
                placeholder={field.placeholder}
                className="w-full rounded-[24px] border border-slate-200 bg-white px-4 py-3 text-sm text-slate-900 outline-none transition placeholder:text-slate-400 focus:border-slate-950"
              />
            </label>
          ))}
        </div>

        <div className="mt-6 flex flex-wrap gap-3">
          <button
            type="button"
            onClick={handleSave}
            className="rounded-full bg-slate-950 px-4 py-2 text-sm font-medium text-white transition hover:bg-slate-800"
          >
            保存设置
          </button>
          <button
            type="button"
            onClick={() => {
              void handleTest()
            }}
            disabled={isTesting}
            className="rounded-full bg-white px-4 py-2 text-sm font-medium text-slate-700 shadow-sm transition hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {isTesting ? '测试中...' : '测试连接'}
          </button>
          <button
            type="button"
            onClick={handleReset}
            className="rounded-full bg-rose-50 px-4 py-2 text-sm font-medium text-rose-700 transition hover:bg-rose-100"
          >
            恢复默认
          </button>
        </div>
      </article>

      <section className="space-y-4">
        {status ? (
          <article className="rounded-[24px] border border-emerald-200 bg-emerald-50 px-5 py-4 text-sm leading-7 text-emerald-800">
            {status}
          </article>
        ) : null}

        {error ? (
          <article className="rounded-[24px] border border-rose-200 bg-rose-50 px-5 py-4 text-sm leading-7 text-rose-700">
            {error}
          </article>
        ) : null}

        <article className="glass-panel rounded-[28px] p-6">
          <p className="text-xs uppercase tracking-[0.3em] text-slate-500">使用建议</p>
          <div className="mt-4 space-y-3 text-sm leading-7 text-slate-700">
            <div className="rounded-3xl bg-white/70 px-4 py-4">
              先填写 <strong>API Key</strong> 和 <strong>Base URL</strong>，再点“测试连接”。
            </div>
            <div className="rounded-3xl bg-white/70 px-4 py-4">
              如果你的中转只兼容部分模型，把上面的模型名改成中转实际支持的名字。
            </div>
            <div className="rounded-3xl bg-white/70 px-4 py-4">
              已开始的费曼会话会沿用会话启动时的设置；改完模型后，建议重新开始一轮新会话。
            </div>
          </div>
        </article>

        <article className="glass-panel rounded-[28px] p-6">
          <p className="text-xs uppercase tracking-[0.3em] text-slate-500">当前已保存</p>
          <div className="mt-4 grid gap-3 md:grid-cols-2">
            {Object.entries(persistedSettings).map(([key, value]) => (
              <div key={key} className="rounded-3xl bg-white/70 px-4 py-4">
                <div className="text-xs uppercase tracking-[0.18em] text-slate-500">{key}</div>
                <div className="mt-2 break-all text-sm font-medium text-slate-900">
                  {key === 'apiKey' ? (value ? '已填写' : '未填写') : value || '未填写'}
                </div>
              </div>
            ))}
          </div>
        </article>
      </section>
    </div>
  )
}
