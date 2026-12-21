"use server";

import { db } from "@/app/_lib/prisma";
import { canUserAddTransaction } from "@/app/_data/can-user-add-transaction";
import { auth } from "@clerk/nextjs/server";
import { revalidatePath } from "next/cache";
import { upsertTransactionSchema, UpsertTransactionSchema } from "./schema";

export const upsertTransaction = async (params: UpsertTransactionSchema) => {
  const { userId } = await auth();
  if (!userId) {
    throw new Error("Unauthorized");
  }
  // Usa só os dados validados: campos extras do cliente são recusados.
  const { id, ...data } = upsertTransactionSchema.parse(params);

  if (id) {
    // Só atualiza se a transação for do próprio usuário.
    const { count } = await db.transaction.updateMany({
      where: { id, userId },
      data,
    });
    if (count === 0) {
      throw new Error("Transação não encontrada");
    }
  } else {
    // O limite do plano grátis também vale no servidor, não só no botão.
    if (!(await canUserAddTransaction())) {
      throw new Error("Limite de transações do plano atingido");
    }
    await db.transaction.create({ data: { ...data, userId } });
  }
  revalidatePath("/transactions");
  revalidatePath("/");
};
