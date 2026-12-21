import { endOfMonth, startOfMonth } from "date-fns";

/**
 * Intervalo [início, fim] de um mês ("01" a "12") do ano informado
 * (por padrão, o ano atual). O código original fixava o ano em 2024 e usava
 * o dia 31 para todos os meses, o que gera datas inválidas em abril, junho etc.
 */
export const getMonthRange = (
  month: string,
  year = new Date().getFullYear(),
) => {
  const monthIndex = Number(month) - 1;
  if (!Number.isInteger(monthIndex) || monthIndex < 0 || monthIndex > 11) {
    throw new Error("Mês inválido");
  }
  const reference = new Date(year, monthIndex, 1);
  return { gte: startOfMonth(reference), lte: endOfMonth(reference) };
};
