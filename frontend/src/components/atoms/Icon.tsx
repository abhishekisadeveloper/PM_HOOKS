import {
  AlertCircle,
  ArrowUp,
  Bell,
  Check,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Circle,
  CircleX,
  Code2,
  Folder,
  FolderOpen,
  Globe,
  History,
  Info,
  List,
  ListChecks,
  MoreHorizontal,
  PanelLeftClose,
  PanelLeftOpen,
  Pencil,
  Plus,
  RotateCcw,
  Settings,
  Shield,
  Smartphone,
  Sparkles,
  Trash2,
  TriangleAlert,
  X,
  Kanban,
  type LucideIcon,
} from "lucide-react";

export type IconName =
  | "check"
  | "panel_left_close"
  | "panel_left_open"
  | "plus"
  | "more_horizontal"
  | "folder_open"
  | "history"
  | "bell"
  | "settings"
  | "web"
  | "api"
  | "shield"
  | "smartphone"
  | "folder"
  | "edit"
  | "trash"
  | "sparkles"
  | "check_circle"
  | "circle"
  | "warning"
  | "list"
  | "kanban"
  | "chevron_left"
  | "chevron_right"
  | "arrow_up"
  | "close"
  | "restart"
  | "cancel"
  | "error"
  | "info"
  | "checklist"
  | "delete_forever";

const ICON_MAP: Record<IconName, LucideIcon> = {
  check: Check,
  panel_left_close: PanelLeftClose,
  panel_left_open: PanelLeftOpen,
  plus: Plus,
  more_horizontal: MoreHorizontal,
  folder_open: FolderOpen,
  history: History,
  bell: Bell,
  settings: Settings,
  web: Globe,
  api: Code2,
  shield: Shield,
  smartphone: Smartphone,
  folder: Folder,
  edit: Pencil,
  trash: Trash2,
  sparkles: Sparkles,
  check_circle: CheckCircle2,
  circle: Circle,
  warning: TriangleAlert,
  list: List,
  kanban: Kanban,
  chevron_left: ChevronLeft,
  chevron_right: ChevronRight,
  arrow_up: ArrowUp,
  close: X,
  restart: RotateCcw,
  cancel: CircleX,
  error: AlertCircle,
  info: Info,
  checklist: ListChecks,
  delete_forever: Trash2,
};

interface IconProps {
  name: IconName;
  size?: number;
  className?: string;
}

export function Icon({ name, size = 18, className = "" }: IconProps) {
  const Component = ICON_MAP[name];
  return <Component size={size} strokeWidth={2} className={className} aria-hidden="true" />;
}
