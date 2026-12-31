import { useState } from "react";
import type { LucideIcon } from "lucide-react";

import {
  LayoutDashboard,
  Building2,
  Users,
  UserRound,
  ClipboardList,
  GraduationCap,
  Handshake,
  FileSignature,
  BarChart3,
  Settings,
  X,
  PanelLeftClose,
  PanelLeftOpen,
  UserCog,
  FileText,
  ShieldCheck,
  ShieldAlert,
} from "lucide-react";

import { NavLink } from "react-router-dom";
import { useAuth } from "../../context/AuthContext";

// ==========================================================
// 1. SIDEBAR PROPS
// ==========================================================

interface SidebarProps {
  isMobileOpen?: boolean;
  onMobileClose?: () => void;
  onCollapseChange?: (collapsed: boolean) => void;
}

// ==========================================================
// 2. USER ROLES
// ==========================================================

type Role =
  | "ADMIN"
  | "MANAGEMENT"
  | "REGIONAL_MANAGER"
  | "INSTITUTIONAL_COORDINATOR"
  | "EMPLOYEE"
  | "TRAINER_COORDINATOR"
  | "TRAINER";

// ==========================================================
// 3. NAVIGATION ITEM INTERFACE
// ==========================================================

interface NavigationItem {
  label: string;
  path: string;
  icon: LucideIcon;
  roles: Role[];
}

// ==========================================================
// 4. ROLE VALIDATION AND NORMALIZATION
// ==========================================================

const validRoles: Role[] = [
  "ADMIN",
  "MANAGEMENT",
  "REGIONAL_MANAGER",
  "INSTITUTIONAL_COORDINATOR",
  "EMPLOYEE",
  "TRAINER_COORDINATOR",
  "TRAINER",
];

function normalizeRole(role: string | undefined): Role | null {
  const normalizedRole = (role || "")
    .trim()
    .toUpperCase()
    .replace(/[\s-]+/g, "_");

  if (validRoles.includes(normalizedRole as Role)) {
    return normalizedRole as Role;
  }

  return null;
}

// ==========================================================
// 5. SIDEBAR NAVIGATION CONFIGURATION
// ==========================================================

const navigationItems: NavigationItem[] = [
  {
    label: "Dashboard",
    path: "/dashboard",
    icon: LayoutDashboard,
    roles: [
      "ADMIN",
      "MANAGEMENT",
      "REGIONAL_MANAGER",
      "INSTITUTIONAL_COORDINATOR",
      "EMPLOYEE",
      "TRAINER_COORDINATOR",
      "TRAINER",
    ],
  },

  {
    label: "Institutions",
    path: "/institutions",
    icon: Building2,
    roles: [
      "ADMIN",
      "MANAGEMENT",
      "REGIONAL_MANAGER",
      "EMPLOYEE",
      "TRAINER_COORDINATOR",
    ],
  },

  {
    label: "Leads",
    path: "/leads",
    icon: ClipboardList,
    roles: [
      "ADMIN",
      "MANAGEMENT",
      "REGIONAL_MANAGER",
      "EMPLOYEE",
    ],
  },

  // ========================================================
  // TRAINER MANAGEMENT
  // ========================================================

  {
    label: "Trainers",
    path: "/trainers",
    icon: UserRound,
    roles: [
      "ADMIN",
      "MANAGEMENT",
      "EMPLOYEE",
      "TRAINER_COORDINATOR",
    ],
  },

  {
    label: "Assignments",
    path: "/assignments",
    icon: Users,
    roles: [
      "ADMIN",
      "MANAGEMENT",
      "EMPLOYEE",
      "TRAINER_COORDINATOR",
      "TRAINER",
    ],
  },

  {
    label: "Training Programs",
    path: "/training-programs",
    icon: GraduationCap,
    roles: [
      "ADMIN",
      "MANAGEMENT",
      "TRAINER_COORDINATOR",
      "TRAINER",
    ],
  },

  {
    label: "Collaborations",
    path: "/collaborations",
    icon: Handshake,
    roles: [
      "ADMIN",
      "MANAGEMENT",
      "EMPLOYEE",
      "REGIONAL_MANAGER",
      "TRAINER_COORDINATOR",
    ],
  },

  {
    label: "Agreements",
    path: "/agreements",
    icon: FileSignature,
    roles: ["ADMIN", "MANAGEMENT", "REGIONAL_MANAGER", "EMPLOYEE", "TRAINER_COORDINATOR"],
  },

  {
    label: "Document Library",
    path: "/documents",
    icon: FileText,
    roles: [
      "ADMIN",
      "MANAGEMENT",
      "REGIONAL_MANAGER",
      "INSTITUTIONAL_COORDINATOR",
      "EMPLOYEE",
      "TRAINER_COORDINATOR",
      "TRAINER",
    ],
  },

  {
    label: "Reports",
    path: "/reports",
    icon: BarChart3,
    roles: [
      "ADMIN",
      "MANAGEMENT",
      "REGIONAL_MANAGER",
      "EMPLOYEE",
      "TRAINER_COORDINATOR",
      "TRAINER",
    ],
  },

  {
    label: "Document Audit",
    path: "/document-audit",
    icon: ShieldCheck,
    roles: ["ADMIN", "MANAGEMENT"],
  },
  {
    label: "Document Security",
    path: "/document-security",
    icon: ShieldAlert,
    roles: ["ADMIN", "MANAGEMENT"],
  },

  {
    label: "Users",
    path: "/users",
    icon: UserCog,
    roles: [
      "ADMIN",
    ],
  },

  {
    label: "Settings",
    path: "/settings",
    icon: Settings,
    roles: [
      "ADMIN",
      "MANAGEMENT",
      "EMPLOYEE",
      "TRAINER_COORDINATOR",
      "TRAINER",
    ],
  },
];

// ==========================================================
// 6. SIDEBAR COMPONENT
// ==========================================================

export default function Sidebar({
  isMobileOpen = false,
  onMobileClose,
  onCollapseChange,
}: SidebarProps) {
  const { user } = useAuth();

  const [isCollapsed, setIsCollapsed] = useState(false);

  // --------------------------------------------------------
  // USER ROLE
  // --------------------------------------------------------

  const userRole = normalizeRole(user?.role);

  // --------------------------------------------------------
  // FILTER NAVIGATION ITEMS BY ROLE
  // --------------------------------------------------------

  const visibleItems = userRole
    ? navigationItems.filter((item) =>
        item.roles.includes(userRole)
      )
    : [];

  // --------------------------------------------------------
  // SIDEBAR WIDTH
  // --------------------------------------------------------

  const sidebarWidth = isCollapsed
    ? "w-[88px]"
    : "w-[260px]";

  // ========================================================
  // 7. COLLAPSE SIDEBAR
  // ========================================================

  const handleCollapse = () => {
    const nextCollapsed = !isCollapsed;

    setIsCollapsed(nextCollapsed);

    onCollapseChange?.(nextCollapsed);
  };

  // ========================================================
  // 9. SIDEBAR UI
  // ========================================================

  return (
    <>
      {/* Mobile Overlay */}

      {isMobileOpen && (
        <button
          type="button"
          aria-label="Close navigation"
          onClick={onMobileClose}
          className="fixed inset-0 z-40 bg-slate-950/40 lg:hidden"
        />
      )}

      {/* Main Sidebar */}

      <aside
        className={`
          fixed inset-y-0 left-0 z-50
          flex flex-col
          border-r border-slate-200
          bg-white
          transition-all duration-200
          ${sidebarWidth}
          ${isMobileOpen ? "translate-x-0" : "-translate-x-full"}
          lg:translate-x-0
        `}
      >
        {/* BRAND SECTION: IOFT logo only */}

        <div className={`flex h-[76px] items-center border-b border-slate-100 ${isCollapsed ? "justify-center px-3" : "justify-between px-5"}`}>
          <div className={`flex shrink-0 items-center justify-center bg-white ${isCollapsed ? "h-12 w-[68px]" : "h-12 w-[112px]"}`}>
            <img
              src="/IOFT_BLACK.svg"
              alt="IOFT logo"
              className={`h-auto w-full object-contain ${isCollapsed ? "max-h-10" : "max-h-11"}`}
            />
          </div>

          {/* Desktop Collapse Button */}

          <button
            type="button"
            onClick={handleCollapse}
            className="hidden rounded-lg p-2 text-slate-400 transition hover:bg-slate-100 hover:text-slate-700 lg:block"
            aria-label={
              isCollapsed
                ? "Expand sidebar"
                : "Collapse sidebar"
            }
          >
            {isCollapsed ? (
              <PanelLeftOpen size={18} />
            ) : (
              <PanelLeftClose size={18} />
            )}
          </button>

          {/* Mobile Close Button */}

          <button
            type="button"
            onClick={onMobileClose}
            className="rounded-lg p-2 text-slate-400 hover:bg-slate-100 lg:hidden"
            aria-label="Close sidebar"
          >
            <X size={19} />
          </button>

        </div>

        {/* NAVIGATION SECTION */}

        <nav className="flex-1 overflow-y-auto px-3 py-6">

          {!isCollapsed && (
            <p className="mb-3 px-3 text-[10px] font-semibold uppercase tracking-[0.16em] text-slate-400">
              Main Menu
            </p>
          )}

          <div className="space-y-1">

            {visibleItems.map((item) => {
              const Icon = item.icon;

              return (
                <NavLink
                  key={item.path}
                  to={item.path}
                  onClick={onMobileClose}
                  title={
                    isCollapsed
                      ? item.label
                      : undefined
                  }
                  className={({ isActive }) =>
                    `group flex items-center gap-3 rounded-lg px-3 py-3 text-sm font-medium transition-colors ${
                      isActive
                        ? "bg-blue-50 text-blue-700"
                        : "text-slate-600 hover:bg-slate-50 hover:text-slate-900"
                    } ${
                      isCollapsed
                        ? "justify-center"
                        : ""
                    }`
                  }
                >
                  <Icon
                    size={19}
                    strokeWidth={1.8}
                  />

                  {!isCollapsed && (
                    <span className="truncate">
                      {item.label}
                    </span>
                  )}

                </NavLink>
              );
            })}

          </div>

        </nav>

        {/* Profile and logout are intentionally kept in the topbar only. */}

      </aside>
    </>
  );
}