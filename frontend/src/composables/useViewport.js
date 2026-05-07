import { computed, onBeforeUnmount, onMounted, ref } from "vue";

export function useViewport() {
  const width = ref(window.innerWidth);
  const update = () => {
    width.value = window.innerWidth;
  };

  onMounted(() => window.addEventListener("resize", update));
  onBeforeUnmount(() => window.removeEventListener("resize", update));

  return {
    width,
    isNarrowScreen: computed(() => width.value <= 760),
    previewColumns: computed(() => (width.value <= 560 ? 1 : width.value <= 960 ? 2 : 3)),
    drawerSize: computed(() => (width.value <= 760 ? "100%" : "520px")),
    fixedActionColumn: computed(() => (width.value <= 760 ? false : "right")),
  };
}
