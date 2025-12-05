export const config = {
  api: {
    url: process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000',
  },
  app: {
    name: 'SaaS Chatbot',
    description: 'Chat with your documents using AI',
  },
  features: {
    maxFileSize: 10 * 1024 * 1024, // 10MB
    supportedFileTypes: ['.pdf', '.docx', '.txt'],
    maxDocumentsPerTenant: {
      free: 10,
      starter: 100,
      pro: -1, // unlimited
    },
  },
}
