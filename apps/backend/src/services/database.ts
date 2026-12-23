import postgres from "postgres";

export type Query = <T>(statement: string, params?: (string | number | null)[]) => Promise<T[]>;
export type Transaction = <T>(run: (query: Query) => Promise<T>) => Promise<T>;
let pool: ReturnType<typeof postgres> | undefined;

export const transaction: Transaction = async <T>(run: (query: Query) => Promise<T>) => {
  if (!process.env.DATABASE_URL) throw Error("Database configuration missing");
  pool ??= postgres(process.env.DATABASE_URL, { prepare: false, max: 5, idle_timeout: 10 });
  return pool.begin(async (tx) => {
    const query: Query = async <R>(statement: string, params: (string | number | null)[] = []) =>
      Array.from(await tx.unsafe(statement, params)) as R[];
    return run(query);
  }) as Promise<T>;
};
