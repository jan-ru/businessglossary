// Used at build time only, so `marked` stays out of the browser bundle.
import { Marked } from 'marked';
import { isPrivate } from './links.js';

const markdown = new Marked({
	renderer: {
		link({ href, tokens }) {
			// `false` leaves the link to marked's own renderer.
			return isPrivate(href) ? this.parser.parseInline(tokens) : false;
		}
	}
});

/** A definition's Markdown as HTML, with a private link reduced to its text. */
export const definitionHtml = (definition: string) => markdown.parse(definition, { async: false });
