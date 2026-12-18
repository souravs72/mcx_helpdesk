import { __ } from "@/translation";
import { defineComponent, h, markRaw, type Component } from "vue";
import { useScreenSize } from "@/composables/screen";
import { useAuthStore } from "@/stores/auth";
import { useUserStore } from "@/stores/user";
import { CUSTOMER_PORTAL_ROOT } from "@/utils";
import { ROUTES } from "@helpdesk/shared/portalRoutes";
import { createRouter, createWebHistory } from "vue-router";
function workspacePage(load: () => Promise<{ default: Component }>, title: string, description: string) {
  return async () => {
    const { default: page } = await load();
    if (!window.apps?.includes("mcx_helpdesk")) return page;

    const { default: Frame } = await import("@/components/MCXPageFrame.vue");
    const content = markRaw(page);
    return defineComponent({
      setup: () => () => h(Frame, { page: content, title: __(title), description: __(description) }),
    });
  };
}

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
    component: workspacePage(
      () => import("@/pages/home/Home.vue"),
      "My activity",
      "Review assigned work, SLA alerts, and your recent activity.",
    ),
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
    component: workspacePage(
      () => import("@/pages/knowledge-base/KnowledgeBaseAgent.vue"),
      "Knowledge base",
      "Find published guidance and manage articles and categories.",
    ),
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
    component: workspacePage(
      () => import("@/pages/customer/Customers.vue"),
      "Customer directory",
      "Find an organization by name, domain, or sales owner.",
    ),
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
    component: workspacePage(
      () => import("@/pages/contact/Contacts.vue"),
      "Contact directory",
      "Find the people associated with your customer organizations.",
    ),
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
    component: workspacePage(
      () => import("@/pages/call-logs/CallLogs.vue"),
      "Call history",
      "Review the calls recorded by your support team.",
    ),
  },
  {
    path: "/supervisor-board",
    name: "SupervisorBoard",
    component: workspacePage(
      () => import("@/pages/supervisor/SupervisorBoard.vue"),
      "Live queue",
      "Monitor open work and intervene before service targets are missed.",
    ),
  },
  {
    path: "/reports",
    name: "Reports",
    component: () => import("@/pages/reports/Reports.vue"),
  },

  {
    path: "/operations",
    name: "MCXOperations",
    component: () => import("@/pages/operations/Operations.vue"),
  },

  // Additonal routes
  {
    path: "/:pathMatch(.*)*",
    name: "Invalid Page",
    component: () => import("@/pages/InvalidPage.vue"),
  },
];

const routes = [
  {
    path: "/",
    component: () => import("@/roots/AgentRoot.vue"),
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
  const { users } = useUserStore();
  if (!users?.fetched) {
    await users.fetch();
  }
});
