"use client";

import { UserButton } from "@clerk/nextjs";
import Image from "next/image";
import Link from "next/link";
import { usePathname } from "next/navigation";

const Navbar = () => {
  const pathname = usePathname();
  return (
    <nav className="flex flex-wrap items-center justify-between gap-y-4 border-b border-solid px-4 py-4 lg:flex-nowrap lg:px-8">
      {/* ESQUERDA */}
      <Image
        src="/logo.svg"
        width={173}
        height={39}
        alt="Anderson Finance"
        className="h-auto w-[140px] lg:w-[173px]"
      />
      {/* LINKS: em celular ficam numa linha própria, abaixo do logo */}
      <div className="order-last flex w-full items-center justify-between text-sm lg:order-none lg:ml-10 lg:mr-auto lg:w-auto lg:justify-start lg:gap-10 lg:text-base">
        <Link
          href="/"
          className={
            pathname === "/"
              ? "font-bold text-primary"
              : "text-muted-foreground"
          }
        >
          Dashboard
        </Link>
        <Link
          href="/transactions"
          className={
            pathname === "/transactions"
              ? "font-bold text-primary"
              : "text-muted-foreground"
          }
        >
          Transações
        </Link>
        <Link
          href="/subscription"
          className={
            pathname === "/subscription"
              ? "font-bold text-primary"
              : "text-muted-foreground"
          }
        >
          Assinatura
        </Link>
      </div>
      {/* DIREITA */}
      <UserButton showName />
    </nav>
  );
};

export default Navbar;
