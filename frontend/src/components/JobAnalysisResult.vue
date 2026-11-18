<script setup>
defineProps({
  analysis: { type: Object, required: true },
})

const verdictType = { 强烈推荐: 'success', 推荐: 'success', 谨慎: 'warning', 不推荐: 'danger' }
</script>

<template>
  <div class="analysis">
    <div class="score">
      <el-tag :type="verdictType[analysis.verdict] || 'info'" size="large">
        {{ analysis.verdict }} · {{ analysis.match_score }} 分
      </el-tag>
      <span class="meta">薪资：{{ analysis.salary_fit || '—' }}　通勤：{{ analysis.commute_note || '—' }}</span>
    </div>
    <div class="cols">
      <div><b>匹配点</b><ul><li v-for="s in analysis.strengths || []" :key="s">{{ s }}</li></ul></div>
      <div><b>差距/风险</b><ul><li v-for="s in analysis.gaps || []" :key="s">{{ s }}</li></ul></div>
    </div>
    <div class="advice"><b>投递建议：</b>{{ analysis.advice || '暂无' }}</div>
    <section v-if="analysis.resume_advice" class="resume-advice">
      <h3>简历修改意见</h3>
      <el-alert v-if="analysis.resume_advice.error" type="warning" :closable="false" :title="analysis.resume_advice.error" />
      <template v-else>
        <p v-if="analysis.resume_advice.summary" class="resume-summary">{{ analysis.resume_advice.summary }}</p>
        <div v-for="(item, index) in analysis.resume_advice.suggestions || []" :key="`${item.section}-${index}`" class="resume-suggestion">
          <b>{{ item.section || `建议 ${index + 1}` }}</b>
          <p v-if="item.current"><span class="suggestion-label">当前：</span>{{ item.current }}</p>
          <p v-if="item.rewrite"><span class="suggestion-label">建议：</span>{{ item.rewrite }}</p>
          <p v-if="item.reason" class="suggestion-reason"><span class="suggestion-label">原因：</span>{{ item.reason }}</p>
        </div>
        <div v-if="analysis.resume_advice.keywords?.length" class="resume-keywords">
          <span>可突出关键词：</span>
          <el-tag v-for="word in analysis.resume_advice.keywords" :key="word" size="small">{{ word }}</el-tag>
        </div>
      </template>
    </section>
  </div>
</template>

<style scoped>
.analysis { padding: 12px 16px; border-radius: var(--radius-analysis-card); background: var(--color-page-canvas); }
.score { display: flex; gap: 16px; align-items: center; margin-bottom: 8px; }
.meta { color: var(--color-text-description); font-size: var(--font-size-caption); }
.cols { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.cols ul { margin: 4px 0; padding-left: 18px; }
.advice { margin-top: 8px; }
.resume-advice { margin-top: 16px; padding-top: 12px; border-top: 1px solid var(--el-border-color-lighter); }
.resume-advice h3 { margin: 0 0 8px; font-size: var(--font-size-heading-small); }
.resume-summary { margin: 0 0 10px; }
.resume-suggestion { margin-top: 10px; }
.resume-suggestion p { margin: 4px 0; line-height: 1.55; white-space: pre-wrap; }
.suggestion-label { color: var(--color-text-description); }
.suggestion-reason { color: var(--color-text-description); }
.resume-keywords { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; margin-top: 12px; }
@media (max-width: 640px) { .cols { grid-template-columns: 1fr; } }
</style>
