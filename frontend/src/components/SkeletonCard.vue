<template>
  <div class="skeleton-card" aria-hidden="true">
    <div class="poster skeleton" />
    <div class="line skeleton" />
    <div class="line short skeleton" />
  </div>
</template>

<style scoped>
.skeleton-card {
  transform: rotate(-2deg);
  opacity: 0.7;
}

.poster {
  aspect-ratio: 2/3;
  margin-bottom: var(--space-sm);
  border: 1px solid var(--color-border);
}

.line {
  height: 12px;
  margin-bottom: 6px;
}

.line.short { width: 55%; }
</style>
