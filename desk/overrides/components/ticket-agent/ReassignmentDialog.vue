<template>
  <Dialog :open="open" :title="__('Request reassignment')" :dismissible="!submitting" :show-close-button="!submitting" @update:open="emit('update:open', $event)">
    <template #default>
      <form id="mcx-reassignment" class="space-y-4" @submit.prevent="submit">
        <p class="text-sm text-ink-gray-7">{{ __("Choose an active agent and give a reason. Configured approval rules apply.") }}</p>
        <FormControl v-model="targetUser" type="select" :label="__('Agent')" :options="options" required />
        <FormControl v-model="reason" type="textarea" :label="__('Reason')" required />
        <p v-if="error" role="alert" class="text-sm text-ink-red-4">{{ error }}</p>
      </form>
    </template>
    <template #actions>
      <Button type="submit" form="mcx-reassignment" variant="solid" :label="__('Submit request')" :loading="submitting" :disabled="!targetUser || !reason.trim() || submitting" />
    </template>
  </Dialog>
</template>
<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { Button, Dialog, FormControl, call, toast } from "frappe-ui";
import { useAgentStore } from "@/stores/agent";
import { __ } from "@/translation";
const props = defineProps<{ open: boolean; ticketName: string }>();
const emit = defineEmits<{ "update:open": [boolean]; updated: [] }>();
const agentStore = useAgentStore();
const targetUser = ref("");
const reason = ref("");
const error = ref("");
const submitting = ref(false);
const options = computed(() => [{ label: __("Select an agent"), value: "" }, ...(agentStore.agents.data || []).map((agent) => ({ label: agent.agent_name, value: agent.user }))]);
watch(() => props.open, async (open) => {
  if (!open) return;
  error.value = "";
  targetUser.value = "";
  reason.value = "";
  try { await agentStore.agents.reload(); } catch { error.value = __("Agents could not be loaded. Close this dialog and retry."); }
});
async function submit() {
  if (submitting.value || !targetUser.value || !reason.value.trim()) return;
  submitting.value = true;
  error.value = "";
  try {
    const result = await call("mcx_helpdesk.api.ticket_status.request_action", {
      ticket_name: props.ticketName, action: "reassign", target_user: targetUser.value, reason: reason.value.trim(),
    });
    toast.success(result.status === "Pending" ? __("Approval requested") : __("Ticket reassigned"));
    emit("updated");
    emit("update:open", false);
  } catch (e: any) { error.value = e?.messages?.[0] || e?.message || __("Reassignment could not be requested."); }
  finally { submitting.value = false; }
}
</script>
