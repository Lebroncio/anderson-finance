"use server";

import { db } from "@/app/_lib/prisma";
import { auth } from "@clerk/nextjs/server";
import { revalidatePath } from "next/cache";
import {
  deleteTransactionSchema,
  DeleteTransactionSchema,
} from "./schema";

export const deleteTransaction = async (params: DeleteTransactionSchema) => {
  const { userId } = await auth();
  if (!userId) {
    throw new Error("Unauthorized");
  }
  const { transactionId } = deleteTransactionSchema.parse(params);
  // Só apaga se a transação for do próprio usuário.
  const { count } = await db.transaction.deleteMany({
    where: { id: transactionId, userId },
  });
  if (count === 0) {
    throw new Error("Transação não encontrada");
  }
  revalidatePath("/transactions");
  revalidatePath("/");
};
