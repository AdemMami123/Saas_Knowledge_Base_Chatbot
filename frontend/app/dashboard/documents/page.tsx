export default function DocumentsPage() {
  return (
    <div className="p-8">
      <div className="flex justify-between items-center mb-8">
        <h1 className="text-3xl font-bold">Documents</h1>
        <button className="px-4 py-2 bg-primary text-primary-foreground rounded-lg hover:opacity-90">
          Upload Document
        </button>
      </div>
      
      <div className="border rounded-lg p-8 text-center">
        <p className="text-muted-foreground">
          No documents yet. Upload your first document to get started!
        </p>
        <p className="text-sm text-muted-foreground mt-2">
          Supported formats: PDF, DOCX, TXT, URLs
        </p>
      </div>
    </div>
  )
}
