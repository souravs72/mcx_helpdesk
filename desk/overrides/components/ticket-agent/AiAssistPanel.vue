<template>
  <div v-if="aiStatus.data?.enabled" class="rounded-lg border border-outline-gray-2 bg-surface-gray-1 p-3">
    <div class="flex items-center justify-between gap-2 mb-2">
      <div class="flex items-center gap-2">
        <LucideSparkles class="size-4 text-ink-violet-5" />
        <span class="text-sm font-semibold text-ink-gray-8">{{ __("AI Assist") }}</span>
      </div>
      <div class="flex gap-1">
        <Button
          v-if="suggestion?.reply || summary"
          size="sm"
          variant="ghost"
          icon="lucide-x"
          :aria-label="__('Dismiss AI Assist result')"
          :tooltip="__('Dismiss')"
          @click="dismissResult"
        />
        <Button
          v-if="aiStatus.data?.suggest_reply"
          size="sm"
          variant="subtle"
          :label="__('Suggest reply')"
          :disabled="summaryLoading"
          :loading="suggestLoading"
          @click="loadSuggestion"
        />
        <Button
          v-if="aiStatus.data?.summarize_ticket"
          size="sm"
          variant="subtle"
          :label="__('Summarize')"
          :disabled="suggestLoading"
          :loading="summaryLoading"
          @click="loadSummary"
        />
      </div>
    </div>

    <div v-if="suggestion?.reply" class="space-y-2">
      <p class="text-xs font-medium text-ink-gray-6">{{ __("Suggested reply") }}</p>
      <div class="rounded-md border border-outline-gray-2 bg-surface-white p-2.5 text-sm text-ink-gray-8 whitespace-pre-wrap">
        {{ suggestion.reply }}
      </div>
      <Button size="sm" variant="solid" :label="__('Use in reply')" @click="useSuggestedReply" />
    </div>

    <section v-else-if="summary" aria-live="polite" class="space-y-2 break-words">
      <div class="flex flex-wrap items-center justify-between gap-2">
        <h3 class="text-sm font-semibold text-ink-gray-9">{{ __("Summary") }}</h3>
        <span class="text-xs text-ink-gray-7">{{ __("Ticket status") }} · {{ summary.status }}</span>
      </div>
      <div v-if="summary.summary" class="rounded-md border border-outline-gray-2 bg-surface-white p-2.5 text-sm text-ink-gray-8 whitespace-pre-wrap">
        {{ summary.summary }}
      </div>
      <template v-if="summary.next_steps.length">
        <h4 class="text-sm font-semibold text-ink-gray-8">{{ __("Proposed actions · unconfirmed") }}</h4>
        <ul class="text-sm text-ink-gray-8 list-disc pl-4 space-y-1">
          <li v-for="step in summary.next_steps" :key="step">{{ step }}</li>
        </ul>
      </template>
      <p class="text-xs text-ink-gray-6">{{ __("AI-selected excerpts. Check the conversation before acting.") }}</p>
    </section>

    <p v-else class="text-xs text-ink-gray-5">
      {{ __("Get AI-generated reply drafts or supervisor summaries for this ticket.") }}
    </p>
  </div>
</template>

<script setup lang="ts">
import { Button, call, createResource, toast } from "frappe-ui";
import { CommunicationAreaSymbol } from "@/composables/mcxCommunication";
import { inject, ref, watch } from "vue";
import { TicketSymbol } from "@/types";
import { __ } from "@/translation";

const ticket = inject(TicketSymbol)!;
const communicationArea = inject(CommunicationAreaSymbol, null);
const suggestion = ref<{ reply?: string; suggestion_id?: string } | null>(null);
const summary = ref<{ status: string; summary: string; next_steps: string[] } | null>(null);
const suggestLoading = ref(false);
const summaryLoading = ref(false);
let stopReplySentListener: (() => void) | undefined;

const aiStatus = createResource({
  url: "mcx_helpdesk.api.ai.get_ai_status",
  auto: true,
});

watch(() => ticket.value.doc?.name, () => {
  suggestion.value = null;
  summary.value = null;
});

watch(
  () => communicationArea?.value,
  (area) => {
    stopReplySentListener?.();
    stopReplySentListener = area?.onReplySent?.(() => {
      suggestion.value = null;
      summary.value = null;
    });
  },
  { immediate: true }
);

function dismissResult() {
  suggestion.value = null;
  summary.value = null;
}

async function loadSuggestion() {
  if (suggestLoading.value || summaryLoading.value) return;
  const id = String(ticket.value.doc.name);
  suggestLoading.value = true;
  summary.value = null;
  try {
    const draft = await call("mcx_helpdesk.api.ai.get_suggested_reply", { ticket_id: id });
    if (String(ticket.value.doc.name) === id) suggestion.value = draft;
  } catch (e) {
    toast.error(__("AI Assist could not complete the request."));
  } finally {
    suggestLoading.value = false;
  }
}

async function loadSummary() {
  if (suggestLoading.value || summaryLoading.value) return;
  const id = String(ticket.value.doc.name);
  summaryLoading.value = true;
  suggestion.value = null;
  summary.value = null;
  try {
    const result = await call("mcx_helpdesk.api.ai.get_ticket_summary", { ticket_id: id });
    if (String(ticket.value.doc.name) === id) summary.value = result;
  } catch (e) {
    toast.error(__("AI Assist could not complete the request."));
  } finally {
    summaryLoading.value = false;
  }
}

async function useSuggestedReply() {
  const text = suggestion.value?.reply;
  if (!text) return;

  const area = communicationArea?.value;
  if (area?.insertDraftReply && await area.insertDraftReply(text)) {
    const suggestionId = suggestion.value?.suggestion_id;
    if (suggestionId) {
      try {
        await call("mcx_helpdesk.api.ai.mark_reply_inserted", {
          ticket_id: String(ticket.value.doc.name),
          suggestion_id: suggestionId,
        });
      } catch {
        toast.error(__("Draft inserted. Could not record the AI outcome."));
        return;
      }
    }
    toast.success(__("AI draft inserted into reply editor"));
    return;
  }

  toast.error(__("Open the ticket reply area and try again"));
}
</script>
