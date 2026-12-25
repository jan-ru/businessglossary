// Links a reader cannot follow: the site is public, and some sources are in a private repository.

/** Remove this when finance-tools becomes public. */
const PRIVATE_REPOSITORY = 'https://github.com/jan-ru/finance-tools';

export const isPrivate = (url: string) =>
	url === PRIVATE_REPOSITORY || url.startsWith(`${PRIVATE_REPOSITORY}/`);

/** A private source as text: the repository and the path in it. */
export const privateSource = (url: string) => {
	const path = url.slice(PRIVATE_REPOSITORY.length + 1).replace(/^blob\/[^/]+\//, '');
	return path ? `finance-tools: ${path}` : 'finance-tools';
};
