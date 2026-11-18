import { defineStore } from 'pinia'
import { api } from '../api'

export const useAppStore = defineStore('app', {
  state: () => ({
    loaded: false,
    initialized: false,
    profile: {},
    hasResume: false,
    resumeName: '',
    models: [],
  }),
  getters: {
    activeModel: (s) => s.models.find((m) => m.is_active) || null,
  },
  actions: {
    async init() {
      await Promise.all([this.refreshProfile(), this.refreshModels()])
      this.loaded = true
    },
    async refreshProfile() {
      const r = await api.getProfile()
      this.initialized = r.initialized
      this.profile = r.profile
      this.hasResume = r.has_resume
      this.resumeName = r.resume_name
    },
    async refreshModels() {
      this.models = await api.listModels()
    },
    async switchModel(id) {
      await api.activateModel(id)
      await this.refreshModels()
    },
  },
})
