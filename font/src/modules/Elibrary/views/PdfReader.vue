<template>
  <main class="pdf-reader-page">
    <header class="reader-toolbar">
      <el-button class="reader-back" text :icon="ArrowLeft" @click="backToBooks">返回书架</el-button>
      <div class="reader-title" :title="title">{{ title }}</div>
      <el-button class="reader-download" text :icon="Download" :disabled="!pdfBlob" @click="download">下载</el-button>
    </header>
    <section v-loading="loading" class="reader-canvas">
      <iframe v-if="pdfUrl" :src="pdfUrl" :title="title" />
      <div v-else-if="error" class="reader-error"><el-icon><DocumentDelete /></el-icon><strong>PDF 打开失败</strong><span>{{ error }}</span><el-button type="primary" @click="loadPdf">重试</el-button></div>
      <div v-else class="reader-empty">正在准备阅读器…</div>
    </section>
  </main>
</template>

<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ArrowLeft, DocumentDelete, Download } from '@element-plus/icons-vue'
import { downloadBookFile, getBook } from '../apis/elibrary.js'

const route=useRoute(), router=useRouter()
const title=ref('PDF 阅读器'), loading=ref(false), error=ref(''), pdfUrl=ref(''), pdfBlob=ref(null)

async function loadPdf(){
  loading.value=true;error.value=''
  try{
    const book=await getBook(route.params.id)
    title.value=book.title||'PDF 阅读器'
    const response=await downloadBookFile(route.params.id)
    pdfBlob.value=response.type==='application/pdf'?response:new Blob([response],{type:'application/pdf'})
    pdfUrl.value=URL.createObjectURL(pdfBlob.value)
  }catch{
    error.value='请确认文件仍存在，并检查图书服务连接。'
  }finally{loading.value=false}
}
function backToBooks(){router.push('/elibrary/books')}
function download(){if(!pdfBlob.value)return;const url=URL.createObjectURL(pdfBlob.value);const link=document.createElement('a');link.href=url;link.download=`${title.value||'book'}.pdf`;link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);ElMessage.success('PDF 下载已开始')}
onMounted(loadPdf)
onBeforeUnmount(()=>{if(pdfUrl.value)URL.revokeObjectURL(pdfUrl.value)})
</script>

<style scoped>
.pdf-reader-page{position:fixed;z-index:1000;inset:0;display:flex;flex-direction:column;overflow:hidden;background:#202a30;color:#f4f7f8}.reader-toolbar{z-index:1;display:grid;height:54px;flex:0 0 54px;grid-template-columns:150px minmax(0,1fr) 100px;align-items:center;gap:12px;padding:0 16px;border-bottom:1px solid #ffffff18;background:#27343b}.reader-toolbar :deep(.el-button){margin:0;color:#e2eaed}.reader-toolbar :deep(.el-button:hover){color:#fff;background:#ffffff12}.reader-title{overflow:hidden;color:#f3f6f7;font-size:13px;font-weight:550;text-align:center;text-overflow:ellipsis;white-space:nowrap}.reader-download{justify-self:end}.reader-canvas{position:relative;min-height:0;flex:1;background:#dfe4e6}.reader-canvas iframe{display:block;width:100%;height:100%;border:0;background:#dfe4e6}.reader-error,.reader-empty{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:13px;color:#718087}.reader-error>.el-icon{font-size:40px;color:#8d9a9f}.reader-error strong{color:#344951;font-size:17px}.reader-error span{font-size:12px}.reader-error :deep(.el-button--primary){--el-button-bg-color:#258b88;--el-button-border-color:#258b88}
@media(max-width:560px){.reader-toolbar{height:50px;flex-basis:50px;grid-template-columns:82px minmax(0,1fr) 62px;gap:5px;padding:0 8px}.reader-toolbar :deep(.el-button){padding:7px 5px;font-size:11px}.reader-title{font-size:11px}}
</style>
