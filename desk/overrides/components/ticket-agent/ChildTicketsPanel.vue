<template>
  <div class="mt-3 rounded-lg border border-outline-gray-2 bg-surface-gray-1 p-3">
    <div
      v-if="parentTicket"
      class="rounded-md border border-outline-gray-2 bg-surface-white px-2.5 py-2"
    >
      <p class="text-xs font-medium text-ink-gray-6">{{ __("Parent ticket") }}</p>
      <button
        class="mt-0.5 text-sm font-semibold text-ink-gray-9 hover:underline"
        type="button"
        @click="openTicket(parentTicket)"
      >
        #{{ parentTicket }}
      </button>
    </div>

    <template v-else>
      <div class="flex items-center justify-between gap-2 mb-2">
        <span class="text-sm font-semibold text-ink-gray-8">{{
          __("Child tickets")
        }}</span>
        <Button
          v-if="canAddChild"
          size="sm"
          variant="subtle"
          :label="__('Add child')"
          @click="showDialog = true"
        />
      </div>

      <p v-if="children.loading" class="text-xs text-ink-gray-5">
        {{ __("Loading…") }}
      </p>
      <p v-else-if="children.error" class="text-xs text-red-600">
        {{ __("Could not load child tickets.") }}
      </p>
      <p v-else-if="!childRows.length" class="text-xs text-ink-gray-5">
        {{
          __(
            "Split work for other departments without showing extra tickets to the customer."
          )
        }}
      </p>
      <ul v-else class="divide-y divide-outline-gray-1">
        <li v-for="child in childRows" :key="child.name">
          <button
            type="button"
            class="w-full text-left py-2 hover:bg-surface-white rounded px-1 -mx-1"
            @click="openTicket(child.name)"
          >
            <p class="text-sm text-ink-gray-9 truncate">{{ child.subject }}</p>
            <div class="flex items-center justify-between gap-2 mt-0.5">
              <span class="text-xs text-ink-gray-5">#{{ child.name }}</span>
              <span class="text-xs text-ink-gray-6">{{ child.status }}</span>
            </div>
          </button>
        </li>
      </ul>
    </template>

    <Dialog
      :open="showDialog"
      :dismissible="!creating"
      :title="__('New child ticket')"
      @update:open="onDialogOpen"
    >
      <template #default>
        <form
          id="mcx-child-ticket-form"
          class="space-y-3"
          @submit.prevent="createChild"
        >
          <FormControl
            v-model="form.subject"
            type="text"
            :label="__('Subject')"
            required
            autofocus
          />
          <FormControl
            v-model="form.description"
            type="textarea"
            :label="__('Description')"
          />
          <FormControl
            v-model="form.agent_group"
            type="text"
            :label="__('Department')"
            :placeholder="__('Leave blank to copy from parent')"
          />
        </form>
      </template>
      <template #actions>
        <div class="flex items-center justify-end gap-2">
          <Button
            variant="subtle"
            :label="__('Cancel')"
            :disabled="creating"
            @click="onDialogOpen(false)"
          />
          <Button
            type="submit"
            form="mcx-child-ticket-form"
            variant="solid"
            :label="__('Create')"
            :loading="creating"
            :disabled="creating || !form.subject.trim()"
          />
        </div>
      </template>
    </Dialog>
  </div>
</template>

<script setup lang="ts">
import { Button, call, Dialog, FormControl, createResource, toast } from "frappe-ui";
import { computed, inject, reactive, ref, watch } from "vue";
import { TicketSymbol } from "@/types";
import { __ } from "@/translation";

const ticket = inject(TicketSymbol)!;
const showDialog = ref(false);
const creating = ref(false);
const form = reactive({
  subject: "",
  description: "",
  agent_group: "",
});

const ticketName = computed(
  () => ticket.value?.doc?.name || ticket.value?.name || ""
);
const parentTicket = computed(() => ticket.value?.doc?.parent_ticket || "");
const canAddChild = computed(
  () => ticket.value?.doc?.status_category !== "Resolved"
);

const children = createResource({
  url: "mcx_helpdesk.api.child_tickets.list_children",
  makeParams: () => ({ parent_ticket: ticketName.value }),
  auto: false,
});

watch(
  ticketName,
  (name) => {
    if (name && !parentTicket.value) {
      children.reload();
    }
  },
  { immediate: true }
);

const childRows = computed(() => children.data || []);

function onDialogOpen(open: boolean) {
  if (creating.value && !open) return;
  showDialog.value = open;
}

function openTicket(name: string) {
  window.open(window.location.origin + "/helpdesk/tickets/" + name, "_blank");
}

async function createChild() {
  if (!form.subject.trim() || !ticketName.value || creating.value) return;
  creating.value = true;
  try {
    await call("mcx_helpdesk.api.child_tickets.create_child", {
      parent_ticket: ticketName.value,
      subject: form.subject.trim(),
      description: form.description,
      agent_group: form.agent_group || undefined,
    });
    toast.success(__("Child ticket created"));
    form.subject = "";
    form.description = "";
    form.agent_group = "";
    showDialog.value = false;
    children.reload();
  } catch (e: any) {
    toast.error(e?.messages?.[0] || e?.message || __("Could not create child ticket"));
  } finally {
    creating.value = false;
  }
}
</script>
