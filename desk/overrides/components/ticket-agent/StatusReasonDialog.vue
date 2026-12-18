<template>
  <Dialog
    :open="open"
    :dismissible="!submitting"
    :show-close-button="!submitting"
    :title="title"
    @update:open="onOpen"
  >
    <template #default>
      <form
        id="mcx-status-reason-form"
        class="space-y-3"
        @submit.prevent="submit"
      >
        <p class="text-p-base text-ink-gray-7">{{ hint }}</p>
        <FormControl
          v-model="reason"
          type="textarea"
          :label="__('Reason')"
          required
          autofocus
        />
      </form>
    </template>
    <template #actions>
      <div class="flex items-center justify-end gap-2">
        <Button
          variant="subtle"
          :label="__('Cancel')"
          :disabled="submitting"
          @click="onOpen(false)"
        />
        <Button
          type="submit"
          form="mcx-status-reason-form"
          variant="solid"
          :label="confirmLabel"
          :loading="submitting"
          :disabled="submitting || !reason.trim()"
        />
      </div>
    </template>
  </Dialog>
</template>

<script setup lang="ts">
import { Button, Dialog, FormControl } from "frappe-ui";
import { computed, ref, watch } from "vue";
import { __ } from "@/translation";

const props = defineProps<{
  open: boolean;
  status: string;
  closing?: boolean;
}>();

const emit = defineEmits<{
  "update:open": [value: boolean];
  submit: [reason: string];
}>();

const reason = ref("");
const submitting = ref(false);

const isRevoke = computed(() => props.status === "Revoked");
const title = computed(() =>
  isRevoke.value ? __("Request revocation") : props.closing ? __("Close or resolve ticket") : __("Reopen ticket")
);
const hint = computed(() =>
  isRevoke.value || props.closing
    ? __("Provide a reason. If approval is configured, the status changes only after approval.")
    : __(
        "This reopens the ticket as {0}. The reason is stored as an internal comment.",
        [props.status]
      )
);
const confirmLabel = computed(() =>
  isRevoke.value || props.closing ? __("Submit") : __("Reopen")
);

watch(
  () => props.open,
  (open) => {
    if (open) {
      reason.value = "";
      submitting.value = false;
    }
  }
);

function onOpen(next: boolean) {
  if (submitting.value && !next) return;
  emit("update:open", next);
}

function submit() {
  if (!reason.value.trim() || submitting.value) return;
  emit("submit", reason.value.trim());
}

defineExpose({
  setSubmitting(value: boolean) {
    submitting.value = value;
  },
});
</script>
