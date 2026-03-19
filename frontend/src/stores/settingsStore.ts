import { create } from 'zustand'
import { createJSONStorage, persist } from 'zustand/middleware'

export interface RuntimeLlmSettings {
  apiKey: string
  baseUrl: string
  plannerModel: string
  searcherModel: string
  researcherModel: string
  teacherModel: string
  judgeModel: string
}

interface SettingsState extends RuntimeLlmSettings {
  replaceSettings: (next: RuntimeLlmSettings) => void
  resetSettings: () => void
}

export const defaultRuntimeLlmSettings: RuntimeLlmSettings = {
  apiKey: '',
  baseUrl: '',
  plannerModel: 'gpt-4o',
  searcherModel: 'gpt-4o-mini',
  researcherModel: 'gpt-4o-mini',
  teacherModel: 'gpt-4o',
  judgeModel: 'gpt-4o',
}

function trimValue(value: string) {
  return value.trim()
}

export function buildLlmHeaders(settings: Partial<RuntimeLlmSettings>) {
  const headers: Record<string, string> = {}
  const apiKey = trimValue(settings.apiKey ?? '')
  const baseUrl = trimValue(settings.baseUrl ?? '')
  const plannerModel = trimValue(settings.plannerModel ?? '')
  const searcherModel = trimValue(settings.searcherModel ?? '')
  const researcherModel = trimValue(settings.researcherModel ?? '')
  const teacherModel = trimValue(settings.teacherModel ?? '')
  const judgeModel = trimValue(settings.judgeModel ?? '')

  if (apiKey) {
    headers['X-LLM-Api-Key'] = apiKey
  }
  if (baseUrl) {
    headers['X-LLM-Base-Url'] = baseUrl
  }
  if (plannerModel) {
    headers['X-LLM-Planner-Model'] = plannerModel
  }
  if (searcherModel) {
    headers['X-LLM-Searcher-Model'] = searcherModel
  }
  if (researcherModel) {
    headers['X-LLM-Researcher-Model'] = researcherModel
  }
  if (teacherModel) {
    headers['X-LLM-Teacher-Model'] = teacherModel
  }
  if (judgeModel) {
    headers['X-LLM-Judge-Model'] = judgeModel
  }

  return headers
}

export const useSettingsStore = create<SettingsState>()(
  persist(
    (set) => ({
      ...defaultRuntimeLlmSettings,
      replaceSettings: (next) =>
        set({
          apiKey: next.apiKey.trim(),
          baseUrl: next.baseUrl.trim(),
          plannerModel: next.plannerModel.trim(),
          searcherModel: next.searcherModel.trim(),
          researcherModel: next.researcherModel.trim(),
          teacherModel: next.teacherModel.trim(),
          judgeModel: next.judgeModel.trim(),
        }),
      resetSettings: () => set(defaultRuntimeLlmSettings),
    }),
    {
      name: 'runtime-llm-settings',
      storage: createJSONStorage(() => localStorage),
      partialize: (state) => ({
        apiKey: state.apiKey,
        baseUrl: state.baseUrl,
        plannerModel: state.plannerModel,
        searcherModel: state.searcherModel,
        researcherModel: state.researcherModel,
        teacherModel: state.teacherModel,
        judgeModel: state.judgeModel,
      }),
    },
  ),
)
