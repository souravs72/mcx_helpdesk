import { directory, loadDirectory } from "@/pages/records/directory";
import { useScreenSize } from "@/composables/screen";
import { useAuthStore } from "@/stores/auth";
import { useUserStore } from "@/stores/user";
import { CUSTOMER_PORTAL_ROOT } from "@/utils";
import { ROUTES } from "@helpdesk/shared/portalRoutes";
import { createRouter, createWebHistory } from "vue-router";
const { isMobileView } = useScreenSize();

export const LOGIN_PAGE = "/login";

// type the meta fields
declare module "vue-router" {
  interface RouteMeta {
    auth?: boolean;
    agent?: boolean;
    admin?: boolean;
    public?: boolean;
    onSuccessRoute?: string;
    parent?: string;
  }
}

const portalRoutes = [
  {
    // Landing is resolved in beforeEach after auth.init() — isManager is not
    // available yet when a sync redirect would run.
    path: "",
    name: "Root",
    component: () => import("@/pages/home/Home.vue"),
  },
  {
    path: "/home",
    name: "Home",
    component: () => import("@/pages/home/Home.vue"),
  },

  {
    path: "/tickets",
    name: "TicketsAgent",
    component: () => import("@/pages/ticket/Tickets.vue"),
  },
  {
    path: "/tickets/:ticketId",
    name: "TicketAgent",
    component: () =>
      import(`@/pages/ticket/${handleMobileView("TicketAgent")}.vue`),
    props: true,
  },
  {
    path: "/tickets/new/:templateId?",
    name: "TicketAgentNew",
    component: () => import("@/pages/ticket/TicketNew.vue"),
    props: true,
    meta: {
      onSuccessRoute: "TicketAgent",
      parent: "TicketsAgent",
    },
  },
  {
    path: "/notifications",
    name: "Notifications",
    component: () => import("@/pages/MobileNotifications.vue"),
  },
  {
    path: "/kb",
    name: "AgentKnowledgeBase",
    component: () => import("@/pages/knowledge-base/KnowledgeBaseAgent.vue"),
  },
  {
    path: "/search",
    name: "SearchAgent",
    component: () => import("@/pages/SearchAgent.vue"),
    meta: { auth: true },
  },
  {
    path: "/kb/articles/:articleId",
    name: "Article",
    component: () => import("@/pages/knowledge-base/Article.vue"),
    props: true,
  },
  {
    path: "/articles/new/:id",
    name: "NewArticle",
    component: () => import("@/pages/knowledge-base/NewArticle.vue"),
    props: true,
  },
  {
    path: "/customers",
    name: "CustomerList",
    component: () => import("@/pages/customer/Customers.vue"),
  },
  {
    path: "/customers/:id",
    name: "Customer",
    component: () => import("@/pages/customer/Customer.vue"),
    props: true,
  },
  {
    path: "/contacts",
    name: "ContactList",
    component: () => import("@/pages/contact/Contacts.vue"),
  },
  {
    path: "/contacts/:id",
    name: "Contact",
    component: () => import("@/pages/contact/Contact.vue"),
    props: true,
  },
  {
    path: "/agents",
    name: "AgentList",
    redirect: "/tickets",
  },
  {
    path: "/teams",
    name: "Teams",
    redirect: "/tickets",
  },
  {
    path: "/teams/:teamId",
    name: "Team",
    redirect: "/tickets",
  },
  {
    path: "/dashboard",
    name: "Dashboard",
    component: () => import("@/pages/dashboard/Dashboard.vue"),
  },
  {
    path: "/call-logs",
    name: "CallLogs",
    component: () => import("@/pages/call-logs/CallLogs.vue"),
  },
  {
    path: "/supervisor-board",
    name: "SupervisorBoard",
    component: () => import("@/pages/supervisor/SupervisorBoard.vue"),
  },
  {
    path: "/reports/:report?",
    name: "Reports",
    component: () => import("@/pages/records/Browser.vue"),
  },

  {
    path: "/operations",
    name: "MCXOperations",
    component: () => import("@/pages/operations/Operations.vue"),
  },

  {
    path: "/records/:slug?/:document?",
    name: "MCXRecords",
    component: () => import("@/pages/records/Browser.vue"),
  },
  {
    path: "/:pathMatch(.*)*",
    name: "Invalid Page",
    component: () => import("@/pages/InvalidPage.vue"),
  },
];

const routes = [
  {
    path: "/",
    component: () => import("@/roots/MCXRoot.vue"),
    children: portalRoutes,
  },
];

const handleMobileView = (componentName: string) => {
  return isMobileView.value ? `Mobile${componentName}` : componentName;
};

export const router = createRouter({
  history: createWebHistory("/helpdesk/"),
  routes,
});

router.beforeEach(async (to, _, next) => {
  const authStore = useAuthStore();
  if (authStore.isLoggedIn) {
    await authStore.init();
  }

  if (!authStore.isLoggedIn) {
    const returnTo = to.fullPath === "/" ? "/helpdesk" : `/helpdesk${to.fullPath}`;
    window.location.assign(`${LOGIN_PAGE}?redirect-to=${encodeURIComponent(returnTo)}`);
  } else if (to.name === "TicketAgent" && !authStore.isAgent) {
    window.location.replace(
      CUSTOMER_PORTAL_ROOT + ROUTES.ticket(to.params.ticketId as string)
    );
  } else if (!authStore.hasDeskAccess) {
    if (window.apps?.includes("mcx_helpdesk") &&
        ["Reports", "MCXRecords", "MCXOperations"].includes(String(to.meta.parent || to.name))) {
      try {
        await loadDirectory();
        if (directory.data?.internal) return next();
      } catch {
        // No staff navigation without a confirmed internal session.
      }
    }
    window.location.replace(window.customer_home_page);
  } else if (to.name === "SupervisorBoard" && !authStore.isManager && !authStore.isAdmin) {
    next({ name: "MCXOperations", replace: true });
  } else if (to.name === "Root") {
    const landing = window.apps?.includes("mcx_helpdesk")
      ? "/operations"
      : authStore.isManager ? "/dashboard" : "/home";
    next({ path: landing, replace: true });
  } else {
    next();
  }
});

router.afterEach(async () => {
  if (!useAuthStore().hasDeskAccess) return;
  const { users } = useUserStore();
  if (!users?.fetched) {
    await users.fetch();
  }
});
