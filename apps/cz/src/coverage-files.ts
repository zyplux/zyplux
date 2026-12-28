import { loadSourceSnapshot } from './source-oracle.ts';

export const loadCoverageFiles = async (directory: string) => {
  const { files } = await loadSourceSnapshot(directory);
  return Object.keys(files).filter(
    file => files[file]?.needs_tests && /\.(?:[mc]?ts|tsx)$/u.test(file) && !/\.d\.[mc]?ts$/u.test(file),
  );
};
