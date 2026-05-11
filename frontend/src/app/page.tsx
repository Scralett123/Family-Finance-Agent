// frontend/src/app/page.tsx
import Link from "next/link";

export default function HomePage(): React.JSX.Element {
  return (
    <main className="min-h-screen flex flex-col items-center justify-center gap-6 p-8 bg-background">
      <div className="text-center space-y-3">
        <h1 className="text-4xl font-bold tracking-tight">家庭财务 AI Agent</h1>
        <p className="text-muted-foreground text-lg max-w-md">
          多模态记账 · 智能分析 · 储蓄规划
        </p>
      </div>
      <Link
        href="/login"
        className="inline-flex items-center justify-center rounded-md bg-primary px-8 py-2.5 text-sm font-medium text-primary-foreground shadow hover:bg-primary/90 transition-colors"
      >
        立即登录
      </Link>
    </main>
  );
}
