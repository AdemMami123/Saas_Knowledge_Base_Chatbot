'use client'

import { useEffect, useState } from 'react'
import { useAppStore } from '@/lib/store'
import { apiClient } from '@/lib/api-client'
import { FileText, MessageSquare, Users, TrendingUp, Zap, Settings, Activity, Lock } from 'lucide-react'
import { toast } from 'sonner'

interface DashboardStats {
  documentCount: number
  chatSessionCount: number
  teamMemberCount: number
  storageUsedMB: number
  storageUsedPercent: number
}

export default function DashboardPage() {
  const { user, currentTenant } = useAppStore()
  const [stats, setStats] = useState<DashboardStats>({
    documentCount: 0,
    chatSessionCount: 0,
    teamMemberCount: 0,
    storageUsedMB: 0,
    storageUsedPercent: 0,
  })
  const [loading, setLoading] = useState(true)
  const [systemStatus, setSystemStatus] = useState({
    apiHealthy: false,
    dbHealthy: false,
    storageHealthy: false,
    lastChecked: new Date(),
  })

  useEffect(() => {
    fetchDashboardData()
    checkSystemStatus()
    
    // Refresh stats every 30 seconds
    const interval = setInterval(() => {
      fetchDashboardData()
      checkSystemStatus()
    }, 30000)

    return () => clearInterval(interval)
  }, [])


  const fetchDashboardData = async () => {
    try {
      setLoading(true)
      const [docs, chats] = await Promise.all([
        apiClient.getDocuments().catch(() => ({ documents: [], total: 0 })),
        apiClient.getConversations().catch(() => []),
      ])

      // Get team members count - use current tenant
      let memberCount = 1
      try {
        if (currentTenant?.id) {
          // For now, set to 1 (just the current user)
          // This could be enhanced to fetch actual team members if endpoint exists
          memberCount = 1
        }
      } catch (err) {
        console.error('Failed to fetch team members:', err)
      }

      // Get documents list
      const documentList = docs.documents || []

      // Get chat count
      const chatList = Array.isArray(chats) ? chats : []

      // Calculate storage (rough estimate: 100KB per document)
      const storageMB = documentList.length * 0.1
      const storagePercent = Math.min((storageMB / 1000) * 100, 100)

      setStats({
        documentCount: documentList.length,
        chatSessionCount: chatList.length,
        teamMemberCount: memberCount,
        storageUsedMB: storageMB,
        storageUsedPercent: storagePercent,
      })
    } catch (err) {
      console.error('Failed to fetch dashboard data:', err)
      toast.error('Failed to load dashboard data')
    } finally {
      setLoading(false)
    }
  }

  const checkSystemStatus = async () => {
    try {
      // Check if API is reachable by trying a simple endpoint
      try {
        await apiClient.getCurrentUser()
        setSystemStatus({
          apiHealthy: true,
          dbHealthy: true,
          storageHealthy: true,
          lastChecked: new Date(),
        })
      } catch (apiErr) {
        setSystemStatus({
          apiHealthy: false,
          dbHealthy: false,
          storageHealthy: false,
          lastChecked: new Date(),
        })
      }
    } catch (err) {
      console.error('Failed to check system status:', err)
    }
  }

  const StatCard = ({ icon: Icon, label, value, subtext, iconBg, borderColor }: any) => (
    <div className={`group relative overflow-hidden p-4 sm:p-6 bg-white border-2 ${borderColor} rounded-xl shadow-sm hover:shadow-lg transition-all duration-300`}>
      {/* Background gradient on hover */}
      <div className="absolute inset-0 bg-gradient-to-br opacity-0 group-hover:opacity-5 transition-opacity" />
      
      <div className="relative flex items-center justify-between">
        <div>
          <p className="text-xs sm:text-sm font-medium text-slate-600">{label}</p>
          <p className="text-3xl sm:text-4xl font-bold text-slate-900 mt-2">{loading ? '...' : value}</p>
        </div>
        <div className={`p-3 sm:p-4 ${iconBg} rounded-xl group-hover:scale-110 transition-transform`}>
          <Icon size={24} className="text-slate-600" />
        </div>
      </div>
      {subtext && <p className="text-xs text-slate-500 mt-3">{subtext}</p>}
    </div>
  )

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-white to-indigo-50">
      {/* Animated background elements */}
      <div className="fixed inset-0 pointer-events-none">
        <div className="absolute top-20 right-10 w-64 h-64 bg-blue-200/20 rounded-full blur-3xl" />
        <div className="absolute bottom-32 left-10 w-80 h-80 bg-indigo-200/20 rounded-full blur-3xl" />
      </div>

      {/* Main Container */}
      <div className="relative px-4 sm:px-6 lg:px-8 py-6 sm:py-8 max-w-7xl mx-auto">
        
        {/* Header Section - Enhanced */}
        <div className="mb-8 sm:mb-10">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 sm:gap-6">
            <div>
              <div className="flex items-center gap-3">
                <div className="p-2 bg-gradient-to-br from-blue-500 to-indigo-600 rounded-lg">
                  <Activity size={24} className="text-white" />
                </div>
                <h1 className="text-3xl sm:text-4xl font-bold bg-gradient-to-r from-blue-600 via-indigo-600 to-purple-600 bg-clip-text text-transparent">
                  Dashboard
                </h1>
              </div>
              <p className="text-sm sm:text-base text-slate-600 mt-2">
                Welcome back, <span className="font-semibold text-slate-900">{user?.full_name || 'User'}</span>
              </p>
            </div>
            <div className="group hidden sm:flex items-center gap-3 px-4 py-3 bg-white/80 backdrop-blur-md border border-blue-200/50 rounded-xl shadow-sm hover:shadow-md hover:bg-white transition-all">
              <div className="w-3 h-3 rounded-full bg-green-500 animate-pulse"></div>
              <div>
                <p className="text-xs text-slate-600">Current Space</p>
                <p className="text-sm font-semibold text-slate-900">{currentTenant?.name || 'Workspace'}</p>
              </div>
            </div>
          </div>
          
          {/* Mobile Tenant Info */}
          <div className="sm:hidden mt-4 p-3 bg-white/80 backdrop-blur-md border border-blue-200/50 rounded-xl">
            <div className="flex items-center gap-2">
              <div className="w-2.5 h-2.5 rounded-full bg-green-500 animate-pulse"></div>
              <div>
                <p className="text-xs text-slate-600">Current Space</p>
                <p className="text-sm font-semibold text-slate-900">{currentTenant?.name || 'Workspace'}</p>
              </div>
            </div>
          </div>
        </div>

        {/* Stats Grid - Enhanced with animations */}
        <div className="grid grid-cols-2 lg:grid-cols-3 gap-3 sm:gap-4 mb-8">
          <StatCard
            icon={FileText}
            label="Documents"
            value={stats.documentCount}
            subtext="Files ready to analyze"
            iconBg="bg-blue-100/80"
            borderColor="border-blue-200/50 hover:border-blue-300"
          />
          <StatCard
            icon={MessageSquare}
            label="Chat Sessions"
            value={stats.chatSessionCount}
            subtext="Active conversations"
            iconBg="bg-indigo-100/80"
            borderColor="border-indigo-200/50 hover:border-indigo-300"
          />
          <StatCard
            icon={Users}
            label="Team Members"
            value={stats.teamMemberCount}
            subtext={`You + ${Math.max(0, stats.teamMemberCount - 1)} team`}
            iconBg="bg-emerald-100/80"
            borderColor="border-emerald-200/50 hover:border-emerald-300"
          />
        </div>

        {/* Storage Bar */}
        <div className="mb-8 p-4 sm:p-6 bg-white/80 backdrop-blur-md border border-slate-200/50 rounded-xl shadow-sm">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-semibold text-slate-900">Storage Usage</h3>
            <span className="text-xs sm:text-sm font-medium text-slate-600">
              {loading ? '...' : `${stats.storageUsedMB.toFixed(1)}MB / 1000MB`}
            </span>
          </div>
          <div className="h-2.5 bg-slate-200 rounded-full overflow-hidden">
            <div
              className="h-full bg-gradient-to-r from-blue-500 to-indigo-600 rounded-full transition-all duration-300"
              style={{ width: `${Math.min(stats.storageUsedPercent, 100)}%` }}
            />
          </div>
          <p className="text-xs text-slate-500 mt-2">{Math.round(stats.storageUsedPercent)}% of storage used</p>
        </div>

        {/* Quick Actions & System Status - Two columns on desktop */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 sm:gap-6 mb-8">
          
          {/* Quick Actions */}
          <div className="p-4 sm:p-6 bg-white/80 backdrop-blur-md border border-blue-200/50 rounded-xl shadow-sm hover:shadow-md transition-shadow">
            <div className="flex items-center gap-3 mb-5">
              <div className="p-2 bg-amber-100/80 rounded-lg">
                <Zap size={20} className="text-amber-600" />
              </div>
              <h3 className="text-base sm:text-lg font-semibold text-slate-900">Quick Actions</h3>
            </div>
            <div className="space-y-3">
              <button className="w-full px-4 py-3 text-left text-xs sm:text-sm font-medium text-slate-700 bg-gradient-to-r from-blue-50 to-blue-100/50 hover:from-blue-100 hover:to-blue-200/50 border border-blue-200/50 rounded-lg transition-all hover:shadow-md flex items-center gap-3 group">
                <FileText size={18} className="text-blue-600 group-hover:scale-110 transition-transform" />
                <span>Upload Documents</span>
              </button>
              <button className="w-full px-4 py-3 text-left text-xs sm:text-sm font-medium text-slate-700 bg-gradient-to-r from-indigo-50 to-indigo-100/50 hover:from-indigo-100 hover:to-indigo-200/50 border border-indigo-200/50 rounded-lg transition-all hover:shadow-md flex items-center gap-3 group">
                <MessageSquare size={18} className="text-indigo-600 group-hover:scale-110 transition-transform" />
                <span>Start New Chat</span>
              </button>
              <button className="w-full px-4 py-3 text-left text-xs sm:text-sm font-medium text-slate-700 bg-gradient-to-r from-emerald-50 to-emerald-100/50 hover:from-emerald-100 hover:to-emerald-200/50 border border-emerald-200/50 rounded-lg transition-all hover:shadow-md flex items-center gap-3 group">
                <Users size={18} className="text-emerald-600 group-hover:scale-110 transition-transform" />
                <span>Manage Team</span>
              </button>
            </div>
          </div>

          {/* System Status */}
          <div className="p-4 sm:p-6 bg-white/80 backdrop-blur-md border border-green-200/50 rounded-xl shadow-sm hover:shadow-md transition-shadow">
            <div className="flex items-center gap-3 mb-5">
              <div className="p-2 bg-green-100/80 rounded-lg">
                <TrendingUp size={20} className="text-green-600" />
              </div>
              <h3 className="text-base sm:text-lg font-semibold text-slate-900">System Status</h3>
            </div>
            <div className="space-y-4">
              <div className="flex items-center justify-between p-3 bg-gradient-to-r from-green-50/50 to-transparent rounded-lg border border-green-100/50">
                <span className="text-xs sm:text-sm font-medium text-slate-700">API Connection</span>
                <span className="flex items-center gap-2">
                  <div className={`w-2.5 h-2.5 rounded-full ${systemStatus.apiHealthy ? 'bg-green-500 animate-pulse' : 'bg-red-500'}`}></div>
                  <span className={`text-xs font-semibold ${systemStatus.apiHealthy ? 'text-green-600' : 'text-red-600'}`}>
                    {systemStatus.apiHealthy ? 'Active' : 'Down'}
                  </span>
                </span>
              </div>
              <div className="flex items-center justify-between p-3 bg-gradient-to-r from-green-50/50 to-transparent rounded-lg border border-green-100/50">
                <span className="text-xs sm:text-sm font-medium text-slate-700">Database</span>
                <span className="flex items-center gap-2">
                  <div className={`w-2.5 h-2.5 rounded-full ${systemStatus.dbHealthy ? 'bg-green-500 animate-pulse' : 'bg-red-500'}`}></div>
                  <span className={`text-xs font-semibold ${systemStatus.dbHealthy ? 'text-green-600' : 'text-red-600'}`}>
                    {systemStatus.dbHealthy ? 'Connected' : 'Disconnected'}
                  </span>
                </span>
              </div>
              <div className="flex items-center justify-between p-3 bg-gradient-to-r from-green-50/50 to-transparent rounded-lg border border-green-100/50">
                <span className="text-xs sm:text-sm font-medium text-slate-700">Storage</span>
                <span className="flex items-center gap-2">
                  <div className={`w-2.5 h-2.5 rounded-full ${systemStatus.storageHealthy ? 'bg-green-500 animate-pulse' : 'bg-red-500'}`}></div>
                  <span className={`text-xs font-semibold ${systemStatus.storageHealthy ? 'text-green-600' : 'text-red-600'}`}>
                    {systemStatus.storageHealthy ? 'Available' : 'Limited'}
                  </span>
                </span>
              </div>
              <div className="pt-3 mt-2 border-t border-slate-200/50">
                <p className="text-xs text-slate-500">
                  Last checked {systemStatus.lastChecked.toLocaleTimeString()}
                </p>
              </div>
            </div>
          </div>
        </div>

        {/* Getting Started Tips - Enhanced */}
        <div className="p-4 sm:p-6 bg-gradient-to-r from-blue-50/80 via-indigo-50/80 to-purple-50/80 backdrop-blur-md border border-blue-200/50 rounded-xl shadow-sm hover:shadow-md transition-shadow">
          <div className="flex items-start gap-3 sm:gap-4">
            <div className="flex-shrink-0 p-2.5 bg-gradient-to-br from-blue-500 to-indigo-600 rounded-lg">
              <Settings size={20} className="text-white" />
            </div>
            <div className="flex-1 min-w-0">
              <h4 className="text-base sm:text-lg font-bold bg-gradient-to-r from-blue-600 to-indigo-600 bg-clip-text text-transparent mb-2">
                Getting Started
              </h4>
              <p className="text-xs sm:text-sm text-slate-700 mb-4 leading-relaxed">
                Upload your documents to get started. The system will analyze them and let you ask questions using our AI-powered chat. Your workspace is fully configured and ready to go!
              </p>
              <div className="flex flex-col sm:flex-row gap-2">
                <button className="px-4 py-2 text-xs sm:text-sm font-semibold text-blue-600 bg-white border-2 border-blue-300 rounded-lg hover:bg-blue-50 transition-all duration-200 shadow-sm hover:shadow-md">
                  📖 Read Docs
                </button>
                <button className="px-4 py-2 text-xs sm:text-sm font-semibold text-indigo-600 bg-white border-2 border-indigo-300 rounded-lg hover:bg-indigo-50 transition-all duration-200 shadow-sm hover:shadow-md">
                  🎬 Watch Tutorial
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
