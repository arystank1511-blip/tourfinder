import { createRouter, createWebHistory } from 'vue-router'

import SearchView from './views/SearchView.vue'

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'search', component: SearchView },
    // other pages are loaded on demand to keep the first bundle small
    { path: '/departures/:id(\\d+)', name: 'departure', component: () => import('./views/DepartureView.vue') },
    { path: '/bookings/:id', name: 'booking', component: () => import('./views/BookingView.vue') },
    { path: '/pay/:ref', name: 'pay', component: () => import('./views/FakePayView.vue') },
    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
  scrollBehavior: (_to, _from, saved) => saved ?? { top: 0 },
})
