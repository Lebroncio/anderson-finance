import {
  TransactionCategory,
  TransactionPaymentMethod,
  TransactionType,
} from "@prisma/client";
import { z } from "zod";

// O banco guarda o valor como Decimal(10, 2): no máximo 99.999.999,99.
export const MAX_TRANSACTION_AMOUNT = 99_999_999.99;

// .strict() recusa campos extras (ex.: createdAt, userId) mandados pelo cliente.
export const upsertTransactionSchema = z
  .object({
    id: z.string().uuid().optional(),
    name: z.string().trim().min(1).max(100),
    amount: z.number().positive().max(MAX_TRANSACTION_AMOUNT),
    type: z.nativeEnum(TransactionType),
    category: z.nativeEnum(TransactionCategory),
    paymentMethod: z.nativeEnum(TransactionPaymentMethod),
    date: z.date().min(new Date("2000-01-01")).max(new Date("2100-12-31")),
  })
  .strict();

export type UpsertTransactionSchema = z.infer<typeof upsertTransactionSchema>;
