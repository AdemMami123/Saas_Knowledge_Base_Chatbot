'use client'

import { useAppStore } from '@/lib/store'
import { FileText, MessageSquare, Users, TrendingUp, Zap, Settings } from 'lucide-react'

export default function DashboardPage() {
  const { user, currentTenant } = useAppStore()

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-white to-indigo-50">
      {/* Main Container */}
      <div className="px-4 sm:px-6 lg:px-8 py-6 sm:py-8">
        
        {/* Header Section - Compact */}
        <div className="mb-6 sm:mb-8">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
            <div>
              <h1 className="text-2xl sm:text-3xl font-bold bg-gradient-to-r from-blue-600 to-indigo-600 bg-clip-text text-transparent">
                Dashboard
              </h1>
              <p className="text-sm sm:text-base text-slate-600 mt-1">
                Welcome back, <span className="font-semibold text-slate-900">{user?.full_name}</span>
              </p>
            </div>
            <div className="hidden sm:flex items-center gap-3 px-4 py-3 bg-blue-50 border border-blue-200 rounded-lg">
              <div className="w-3 h-3 rounded-full bg-green-500"></div>
              <div>
                <p className="text-xs text-slate-600">Current Space</p>
                <p className="text-sm font-semibold text-slate-900">{currentTenant?.name}</p>
              </div>
            </div>
          </div>
          
          {/* Mobile Tenant Info */}
          <div className="sm:hidden mt-4 p-3 bg-blue-50 border border-blue-200 rounded-lg">
            <div className="flex items-center gap-2">
              <div className="w-2.5 h-2.5 rounded-full bg-green-500"></div>
              <div>
                <p className="text-xs text-slate-600">Current Space</p>
                <p className="text-sm font-semibold text-slate-900">{currentTenant?.name}</p>
              </div>
            </div>
          </div>
        </div>

        {/* Stats Grid - 3 columns on desktop, 1-2 on mobile */}
        <div className="grid grid-cols-2 lg:grid-cols-3 gap-3 sm:gap-4 mb-6 sm:mb-8">
          {/* Total Documents */}
          <div className="col-span-1 p-4 sm:p-6 bg-white border border-blue-100 rounded-xl shadow-sm hover:shadow-md transition-shadow">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-xs sm:text-sm font-medium text-slate-600">Documents</p>
                <p className="text-2xl sm:text-3xl font-bold text-slate-900 mt-1 sm:mt-2">0</p>
              </div>
              <div className="p-2.5 sm:p-3 bg-blue-100 rounded-lg">
                <FileText size={20} className="text-blue-600" />
              </div>
            </div>
            <p className="text-xs text-slate-500 mt-2 sm:mt-3">Ready to upload</p>
          </div>

          {/* Chat Sessions */}
          <div className="col-span-1 p-4 sm:p-6 bg-white border border-indigo-100 rounded-xl shadow-sm hover:shadow-md transition-shadow">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-xs sm:text-sm font-medium text-slate-600">Chat Sessions</p>
                <p className="text-2xl sm:text-3xl font-bold text-slate-900 mt-1 sm:mt-2">0</p>
              </div>
              <div className="p-2.5 sm:p-3 bg-indigo-100 rounded-lg">
                <MessageSquare size={20} className="text-indigo-600" />
              </div>
            </div>
            <p className="text-xs text-slate-500 mt-2 sm:mt-3">Start chatting</p>
          </div>

          {/* Team Members */}
          <div className="col-span-2 lg:col-span-1 p-4 sm:p-6 bg-white border border-emerald-100 rounded-xl shadow-sm hover:shadow-md transition-shadow">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-xs sm:text-sm font-medium text-slate-600">Team Members</p>
                <p className="text-2xl sm:text-3xl font-bold text-slate-900 mt-1 sm:mt-2">1</p>
              </div>
              <div className="p-2.5 sm:p-3 bg-emerald-100 rounded-lg">
                <Users size={20} className="text-emerald-600" />
              </div>
            </div>
            <p className="text-xs text-slate-500 mt-2 sm:mt-3">You + team</p>
          </div>
        </div>

        {/* Quick Actions & Info - Two columns on desktop, stacked on mobile */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 sm:gap-6">
          
          {/* Quick Actions */}
          <div className="p-4 sm:p-6 bg-white border border-blue-100 rounded-xl shadow-sm">
            <div className="flex items-center gap-2 mb-4">
              <Zap size={18} className="text-amber-600" />
              <h3 className="text-sm sm:text-base font-semibold text-slate-900">Quick Actions</h3>
            </div>
            <div className="space-y-2.5">
              <button className="w-full px-4 py-2 sm:py-2.5 text-left text-xs sm:text-sm font-medium text-slate-700 bg-blue-50 hover:bg-blue-100 rounded-lg transition-colors flex items-center gap-2">
                <FileText size={16} />
                <span>Upload Documents</span>
              </button>
              <button className="w-full px-4 py-2 sm:py-2.5 text-left text-xs sm:text-sm font-medium text-slate-700 bg-indigo-50 hover:bg-indigo-100 rounded-lg transition-colors flex items-center gap-2">
                <MessageSquare size={16} />
                <span>Start New Chat</span>
              </button>
              <button className="w-full px-4 py-2 sm:py-2.5 text-left text-xs sm:text-sm font-medium text-slate-700 bg-emerald-50 hover:bg-emerald-100 rounded-lg transition-colors flex items-center gap-2">
                <Users size={16} />
                <span>Manage Team</span>
              </button>
            </div>
          </div>

          {/* System Status */}
          <div className="p-4 sm:p-6 bg-white border border-green-100 rounded-xl shadow-sm">
            <div className="flex items-center gap-2 mb-4">
              <TrendingUp size={18} className="text-green-600" />
              <h3 className="text-sm sm:text-base font-semibold text-slate-900">System Status</h3>
            </div>
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-xs sm:text-sm text-slate-600">API Connection</span>
                <span className="flex items-center gap-1.5">
                  <div className="w-2 h-2 rounded-full bg-green-500"></div>
                  <span className="text-xs font-medium text-green-600">Active</span>
                </span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-xs sm:text-sm text-slate-600">Database</span>
                <span className="flex items-center gap-1.5">
                  <div className="w-2 h-2 rounded-full bg-green-500"></div>
                  <span className="text-xs font-medium text-green-600">Connected</span>
                </span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-xs sm:text-sm text-slate-600">Storage</span>
                <span className="flex items-center gap-1.5">
                  <div className="w-2 h-2 rounded-full bg-green-500"></div>
                  <span className="text-xs font-medium text-green-600">Available</span>
                </span>
              </div>
              <div className="pt-2 mt-3 border-t border-slate-100">
                <p className="text-xs text-slate-500">Last checked just now</p>
              </div>
            </div>
          </div>
        </div>

        {/* Getting Started Tips - Compact */}
        <div className="mt-6 sm:mt-8 p-4 sm:p-6 bg-gradient-to-r from-blue-50 to-indigo-50 border border-blue-200 rounded-xl">
          <div className="flex items-start gap-3 sm:gap-4">
            <div className="flex-shrink-0 p-2 bg-blue-100 rounded-lg mt-1">
              <Settings size={18} className="text-blue-600" />
            </div>
            <div className="flex-1 min-w-0">
              <h4 className="text-sm sm:text-base font-semibold text-slate-900 mb-2">Getting Started</h4>
              <p className="text-xs sm:text-sm text-slate-700 mb-3">
                Start by uploading your documents, then use the chat feature to ask questions about them. Your workspace is ready to go!
              </p>
              <div className="flex flex-col sm:flex-row gap-2">
                <button className="px-3 py-1.5 text-xs sm:text-sm font-medium text-blue-600 bg-white border border-blue-300 rounded-lg hover:bg-blue-50 transition-colors">
                  Read Docs
                </button>
                <button className="px-3 py-1.5 text-xs sm:text-sm font-medium text-blue-600 bg-white border border-blue-300 rounded-lg hover:bg-blue-50 transition-colors">
                  Watch Tutorial
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
