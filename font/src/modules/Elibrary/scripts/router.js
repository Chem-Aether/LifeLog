export default [
  { path: '/elibrary/read/:id', name: 'ElibraryPdfReader', component: () => import('../views/PdfReader.vue') },
  { path: '/elibrary', component: () => import('../views/LibraryLayout.vue'), redirect: '/elibrary/books', children: [{ path: 'books', component: () => import('../views/Books.vue') }, { path: 'manage', component: () => import('../views/Books.vue') }] },
]
