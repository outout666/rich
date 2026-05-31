<template>
  <el-tag :type="tagType" effect="dark" round>
    {{ formattedValue }}
  </el-tag>
</template>

<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{
  value: number
}>()

const formattedValue = computed(() => props.value.toFixed(1))
const tagType = computed(() => {
  if (props.value >= 80) return 'success'
  if (props.value >= 60) return 'warning'
  return 'info'
})
</script>
