# Profile design and maintenance

The profile is a personal engineering workspace for a final-year student transitioning from cybersecurity into AI Engineering. Keep claims modest, project descriptions specific, and learning separate from practical experience.

## Design system

| Token | Value | Use |
| :--- | :--- | :--- |
| Primary blue | `#1D71B8` | Headings, code keys, rules, folder back |
| Sky blue | `#36A9D1` | Folder front and small graphic accents |
| Ivory | `#FCFCEE` | Opaque SVG canvas |
| Warm gray | `#E3E3D3` | Borders, panel bars, paper layers |
| Graphite | `#313234` | Body copy, outlines, folder shadow |

SVG typography uses Arial/Helvetica for editorial text and Consolas/Liberation Mono for code and labels. Native Markdown inherits GitHub's typography. No remote fonts, image services, CSS frameworks, or scripts in SVG are required. Motion is contained in local SVG CSS.

Use a 4 px spacing basis. Desktop panels use a 960-unit canvas with 40-unit header margins. Compact variants have a 600-unit canvas, larger relative type, and stacked content. GitHub `<picture>` selects these variants below 600 px. The static ivory canvas and graphite/blue text remain readable in both GitHub themes. Sky blue is for illustration, not small text on ivory.

Keep the intro panel valid Python-inspired notation, without shell prompts or typing effects. Keep text as real SVG text with accessible titles, descriptions, and meaningful README alternatives. All major panels use explicit viewBox values and intrinsic dimensions.

## Motion system

Motion belongs to existing layout elements. The folder gently settles and lifts its paper, the header rule and section dividers carry small blue markers, the Python panel has a reading guide, and the footer's margin carries a sky-blue accent. Headlines, body copy, and statistics remain stationary and fully visible.

Use a six-second folder cycle, twelve-second editorial/reading cycles, and an eight-second footer cycle. Cubic-bezier easing `.45,0,.55,1` provides smooth reversals without jump cuts. Keep the folder's placement transform on its outer group and animate nested groups, so mobile and desktop positions stay intact.

Every animated SVG includes `prefers-reduced-motion: reduce`, which removes motion when the SVG is viewed directly. The README also uses `<picture>` to select explicit `-still.svg` variants when reduced motion is enabled, including compact variants on mobile. This handles image contexts that do not forward the motion preference into embedded SVG CSS. There are no JavaScript, SMIL elements, remote resources, opacity-based text reveals, or layout shifts. The loop is decorative and communicates no essential information.

When editing an animated asset, regenerate its `-still.svg` sibling by removing its `<style>` block and the immediately following whitespace. The validator checks that both compositions stay identical, and rejects animated SVGs without reduced-motion handling.

Validate animation at sampled points throughout its cycle, with both ordinary and reduced motion. Also verify it in SVG image elements, as used by GitHub. CSS transform reference boxes follow the [MDN transform-box reference](https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/Properties/transform-box), and the static fallback follows the [MDN reduced-motion reference](https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/At-rules/@media/prefers-reduced-motion).

## Content and evidence

The audit baseline is commit `5ec93c9963076f551f6b022f50f973f1381d4de3`. Its history remains available in git; the redesign is isolated on `codex/ai-engineering-profile`.

Historical README revisions `95c0f76` and `f6f1548` contained training reports, lab records, project posts, and award evidence that the latest README had omitted. Those links were restored under collapsible sections rather than discarded. External evidence remains the original author's record, not a new independent certification of each claim.

The owner clarified on 30 November 2026 that SADAR's Honorable Mention I at Bank Indonesia CREATHON and second place at the school's CBPR Creathon are separate achievements. Both are retained with distinct event names.

The multi-agent Hub development is private and distinct from the public personal-workspace Hub repository. Do not link the selected multi-agent project to the public project. ISO Harness AI and Kaelo also have no private repository links or internal project data in the profile.

The earlier CyberAtlas, CTF Writeups, and Cybersecurity Portfolio repositories were verified private during the audit. Their names and historical work remain in the archive; public 404 links and error cards were removed. Recheck visibility before restoring links.

Unused technology/social badges, failed pin cards, and the decorative snake were removed only after a repository-wide reference check. Relevant tools remain represented in text. Six local badges replace the previous external badge wall.

## Updating the cards

From the repository root, with GitHub CLI authenticated:

```sh
python scripts/update_profile.py
python scripts/validate_profile.py
python -m unittest discover -s tests
```

`PROFILE_USER` defaults to `wh1techapel`. GitHub Actions provides the repository owner's handle and `GH_TOKEN` through environment variables. No pip or npm install is needed.

The generator uses the public `/users/{username}/repos` REST endpoint, paginates all owned repositories, and explicitly rejects private repositories, forks, and foreign owners. It fetches language bytes only for repositories that pass those checks. It does not read private repository contents, private contribution counts, or private language data.

The first card shows the number of public non-fork repositories, total stars on those repositories, and the most recent public push date. Push dates can include automation and are not a measure of time spent learning. The language card aggregates GitHub language bytes, with the six largest languages plus Other where needed. Percentages are not proficiency scores and rounding may not sum to exactly 100%.

Both cards carry a UTC snapshot date. All network requests complete before existing cards are replaced. A failure exits the job without committing changes; the previous snapshot stays visible with its date. There are no fabricated fallback numbers or external image endpoints.

The existing daily schedule at 07:00 WIB and manual trigger are preserved. Changes to the generator or workflow on main also refresh the cards. A branch guard prevents automatic card commits outside main. This workflow becomes active with the redesign only after the owner reviews and merges it.

The workflow grants `contents: write` solely to commit the two generated SVG files. It serializes runs and only commits if the cards changed. Keep the generator read-only with respect to GitHub APIs.

## Validation and review

The local validator checks every SVG's XML, palette, dimensions, accessible title, external-resource safety, and Markdown references. It fails if assets become orphaned. It does not make external network requests or assess text geometry.

For visual edits, render the README and each SVG in a browser. Inspect at 320, 375, 768, and 1280 px in light and dark themes. Check SVG text bounds and intersections with neighboring text. Open all disclosure sections to review tables and evidence links on mobile.

GitHub and email destinations can be verified automatically, but LinkedIn and Instagram may require sign-in or block automated requests. Preserve valid original evidence URLs in that case, and report access limits rather than claiming the records were independently verified.
