import { createApp } from 'vue'
import { create, NButton, NConfigProvider, NInput, NTag } from 'naive-ui'
import App from './App.vue'
import './style.css'
const naive=create({components:[NButton,NConfigProvider,NInput,NTag]})
createApp(App).use(naive).mount('#app')
