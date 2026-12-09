<script setup lang="ts">defineProps<{ class?: string }>()</script>
<template><div :class="cn('rounded-2xl border-2 border-border bg-card text-card-foreground shadow-sm', $props.class)"><slot /></div></template>
