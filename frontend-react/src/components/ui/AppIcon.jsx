/**
 * Icon map — lucide-react, kích thước thống nhất UI PACS++
 */
import {
  LayoutList,
  Search,
  FolderOpen,
  Settings,
  HelpCircle,
  KeyRound,
  LogOut,
  Sparkles,
  FileText,
  Eye,
  Columns2,
  Upload,
  Stethoscope,
  User,
  Loader2,
  AlertCircle,
  BookOpen,
  X,
  MessageSquare,
  Send,
  Trash2,
  Menu,
  Plus,
} from 'lucide-react'

const ICONS = {
  worklist: LayoutList,
  search: Search,
  studies: FolderOpen,
  admin: Settings,
  help: HelpCircle,
  password: KeyRound,
  logout: LogOut,
  rag: Sparkles,
  keyword: FileText,
  report: FileText,
  view: Eye,
  compare: Columns2,
  upload: Upload,
  medical: Stethoscope,
  user: User,
  loading: Loader2,
  alert: AlertCircle,
  guide: BookOpen,
  close: X,
  chat: MessageSquare,
  send: Send,
  delete: Trash2,
  menu: Menu,
  plus: Plus,
}

export default function AppIcon({ name, size = 18, className = '', strokeWidth = 2 }) {
  const Icon = ICONS[name]
  if (!Icon) return null
  return (
    <Icon
      size={size}
      strokeWidth={strokeWidth}
      className={`app-icon ${className}`.trim()}
      aria-hidden
    />
  )
}
