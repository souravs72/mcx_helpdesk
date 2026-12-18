<template>
  <Resizer class="flex flex-col border-s h-full overflow-hidden" side="right">
    <TicketDetailsTab class="min-h-0 flex-1" />
    <div
      class="min-h-0 max-h-[45%] space-y-3 overflow-y-auto border-t border-outline-gray-1 px-4 py-3"
    >
      <div
        v-if="slaRiskBanner.visible"
        class="rounded-lg border px-3 py-2.5"
        :class="slaRiskBanner.wrapClass"
      >
        <div class="flex items-center gap-2">
          <LucideClock
            class="size-3.5 shrink-0"
            :class="slaRiskBanner.iconClass"
          />
          <span
            class="text-sm font-semibold leading-tight"
            :class="slaRiskBanner.textClass"
          >
            {{ slaRiskBanner.title }}
          </span>
          <Badge
            :label="slaRiskBanner.badge"
            :theme="slaRiskBanner.badgeTheme"
            variant="subtle"
            class="ml-auto shrink-0"
          />
        </div>
        <p
          class="mt-1 pl-5 text-xs leading-tight opacity-80"
          :class="slaRiskBanner.textClass"
        >
          {{ slaRiskBanner.detail }}
        </p>
      </div>

      <AiAssistPanel />
      <ChildTicketsPanel />
    </div>
  </Resizer>
</template>

<script setup lang="ts">
import Resizer from "@/components/Resizer.vue";
import AiAssistPanel from "@/components/ticket-agent/AiAssistPanel.vue";
import ChildTicketsPanel from "@/components/ticket-agent/ChildTicketsPanel.vue";
import TicketDetailsTab from "@/components/ticket-agent/TicketDetailsTab.vue";
import { __ } from "@/translation";
import { TicketSymbol } from "@/types";
import { Badge } from "frappe-ui";
import { computed, inject } from "vue";
import LucideClock from "~icons/lucide/clock";

const ticket = inject(TicketSymbol)!;

const slaRiskBanner = computed(() => {
  const doc = ticket.value?.doc;
  if (!doc) return { visible: false };

  const risk = doc.mcx_sla_risk_level;
  if (!risk || risk === "None" || doc.agreement_status === "Failed") {
    return { visible: false };
  }

  const pct = doc.mcx_sla_risk_pct ? `${Math.round(doc.mcx_sla_risk_pct)}%` : "";
  const target = doc.mcx_sla_risk_target || __("SLA");
  const detail = __("{0} window {1} elapsed — act before SLA breach.", [
    target,
    pct,
  ]);

  if (risk === "Critical") {
    return {
      visible: true,
      title: __("SLA breach imminent"),
      badge: __("Critical"),
      badgeTheme: "red",
      wrapClass: "border-red-200 bg-red-50",
      iconClass: "text-red-500",
      textClass: "text-red-700",
      detail,
    };
  }

  return {
    visible: true,
    title: __("SLA deadline approaching"),
    badge: __("Warning"),
    badgeTheme: "amber",
    wrapClass: "border-amber-200 bg-amber-50",
    iconClass: "text-amber-500",
    textClass: "text-amber-800",
    detail,
  };
});
</script>
