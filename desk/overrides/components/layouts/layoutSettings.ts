import { ref } from "vue";
import LucideBookOpen from "~icons/lucide/book-open";
import LucideUsers from "~icons/lucide/users";
import LucideTicket from "~icons/lucide/ticket";
import LucideLayoutDashboard from "~icons/lucide/layout-dashboard";
import LucideFolderOpen from "~icons/lucide/folder-open";
import LucideHome from "~icons/lucide/home";

import LucideClipboardList from "~icons/lucide/clipboard-list";
import { OrganizationsIcon } from "@/components/icons";
import PhoneIcon from "@/components/icons/PhoneIcon.vue";
import { __ } from "@/translation";

/**
 * Shared rather than local to Sidebar.vue: the command palette opens it too, and
 * the palette is the discovery surface for the shortcut system.
 */
export const showShortcutsModal = ref(false);

/** MCX agent sidebar — Helpdesk order (Home first) plus Live Queue and Reports. */
const standardOptions = [
  {
    label: __("Home"),
    icon: LucideHome,
    to: "Home",
  },
  {
    label: __("Dashboard"),
    icon: LucideLayoutDashboard,
    to: "Dashboard",
  },
  {
    label: __("Tickets"),
    icon: LucideTicket,
    to: "TicketsAgent",
  },
  {
    label: __("Operations"),
    icon: LucideClipboardList,
    to: "MCXOperations",
  },
  {
    label: __("Reports"),
    icon: LucideClipboardList,
    to: "Reports",
  },
  {
    label: __("Knowledge Base"),
    icon: LucideBookOpen,
    to: "AgentKnowledgeBase",
  },
  {
    label: __("Customers"),
    icon: OrganizationsIcon,
    to: "CustomerList",
  },
  {
    label: __("Contacts"),
    icon: LucideUsers,
    to: "ContactList",
  },
  {
    label: __("Call Logs"),
    icon: PhoneIcon,
    to: "CallLogs",
  },
];

export const agentPortalSidebarOptions = window.apps?.includes("mcx_helpdesk")
  ? [
      { label: __("Workspace"), icon: LucideHome, to: "MCXOperations" },
      { label: __("Records"), icon: LucideFolderOpen, to: "MCXRecords" },
      ...standardOptions.filter(({ to }) =>
        ["TicketsAgent", "Reports", "AgentKnowledgeBase", "CallLogs"].includes(to)
      ),
    ]
  : standardOptions;
