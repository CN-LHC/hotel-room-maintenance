import { createRouter, createWebHistory } from "vue-router";
import DashboardView from "../views/DashboardView.vue";
import RoomsView from "../views/RoomsView.vue";
import TypesView from "../views/TypesView.vue";
import ChannelsView from "../views/ChannelsView.vue";

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: "/", redirect: "/dashboard" },
    { path: "/dashboard", name: "dashboard", component: DashboardView },
    { path: "/rooms", name: "rooms", component: RoomsView },
    { path: "/types", name: "types", component: TypesView },
    { path: "/channels", name: "channels", component: ChannelsView },
    { path: "/:pathMatch(.*)*", redirect: "/dashboard" },
  ],
});
