import { computed, type InjectionKey, reactive, ref, watch } from "vue";
import { dependencyGraph, dependencyTrace } from "../model/dependencies";
import { useEditor } from "../store/editor";

export const traceKey: InjectionKey<ReturnType<typeof useVariableTrace>> = Symbol("variableTrace");

/** Board-local state. Tracing must never change the composition or its history. */
export function useVariableTrace() {
  const editor = useEditor();
  const open = ref(false);
  const root = ref("");
  const graph = computed(() =>
    editor.flat?.dependencies && !editor.building
      ? dependencyGraph(editor.flat, editor.doc?.fields ?? [], editor.phases, editor.volumePhases)
      : null,
  );
  const trace = computed(() =>
    graph.value?.symbols.has(root.value) ? dependencyTrace(graph.value, root.value) : null,
  );
  function start(id = "") {
    if (!graph.value || (id && !graph.value.symbols.has(id))) return;
    open.value = true;
    root.value = id;
  }
  function close() {
    open.value = false;
    root.value = "";
  }
  watch([() => editor.path, () => editor.doc?.id], close);
  watch(graph, (next) => {
    if (next && !next.symbols.has(root.value)) root.value = "";
  });
  return reactive({ open, graph, trace, start, close });
}
