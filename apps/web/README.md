# sv

Everything you need to build a Svelte project, powered by [`sv`](https://github.com/sveltejs/cli).

## Creating a project

If you're seeing this, you've probably already done this step. Congrats!

```sh
# create a new project
npx sv create my-app
```

To recreate this project with the same configuration:

```sh
# recreate this project
bun x sv@1.10.0 create --template minimal --types ts --add prettier eslint vitest="usages:component,unit" tailwindcss="plugins:none" sveltekit-adapter="adapter:bun" drizzle="database:postgresql+postgresql:postgres.js+docker:no" --install bun web
```

## Adding features

Add features to your project with `sv add`:

```sh
npx sv add
```

For example, to add Tailwind CSS:

```sh
npx sv add tailwindcss
```

## Developing

Once you've created a project and installed dependencies with `npm install` (or `pnpm install` or `yarn`), start a development server:

```sh
npm run dev

# or start the server and open the app in a new browser tab
npm run dev -- --open
```

## Building

To create a production version of your app:

```sh
npm run build
```

You can preview the production build with `npm run preview`.

## Third-party libraries

| Library                                | License | Used for             |
| -------------------------------------- | ------- | -------------------- |
| sveltekit-superforms                   | MIT     | Forms                |
| zod                                    | MIT     | Validation           |
| qrcode                                 | MIT     | Generating sample QR |
| qr-scanner                             | MIT     | Scanning sample QR   |
| @lucide/svelte                         | ISC     | Icons                |
| @fontsource-variable/plus-jakarta-sans | OFL-1.1 | Font                 |

## Specimen screen review

Use a 390 × 844 viewport and synthetic patient data. The Figma frames include a phone status bar. Browser captures start at the web content.

| Figma reference | Existing web route under `/app/laboran` | What to verify |
| --- | --- | --- |
| [Daftar Spesimen](https://www.figma.com/design/e5oxsftNTFdfRk6jzt8CuI/TBC-Desain?node-id=59-6207) | `/sampel` | Each specimen has its own QR code and status, including multiple samples from one patient. |
| [Data Pasien](https://www.figma.com/design/e5oxsftNTFdfRk6jzt8CuI/TBC-Desain?node-id=2-2) and [Skrining](https://www.figma.com/design/e5oxsftNTFdfRk6jzt8CuI/TBC-Desain?node-id=142-8548) | `/sampel/baru` | Select an existing record or choose Pasien baru. Existing demographics stay read-only. |
| [Lab Sampel](https://www.figma.com/design/e5oxsftNTFdfRk6jzt8CuI/TBC-Desain?node-id=269-975) and [facility picker](https://www.figma.com/design/e5oxsftNTFdfRk6jzt8CuI/TBC-Desain?node-id=49-801) | `/sampel/baru` | The origin follows the session. Only compatible examining facilities can be selected. |
| [QR Code](https://www.figma.com/design/e5oxsftNTFdfRk6jzt8CuI/TBC-Desain?node-id=218-34) and [Status Sampel](https://www.figma.com/design/e5oxsftNTFdfRk6jzt8CuI/TBC-Desain?node-id=17-1147) | `/sampel/[code]/qr` and `/status` | Check the print label, remaining storage time, recorded milestones and undated pending steps. |
| [Pindai QR Sampel](https://www.figma.com/design/e5oxsftNTFdfRk6jzt8CuI/TBC-Desain?node-id=7-163) and [rejection sheet](https://www.figma.com/design/e5oxsftNTFdfRk6jzt8CuI/TBC-Desain?node-id=18-1815) | `/sampel/[code]/kelayakan` | Confirm receipt. All four checks are needed to accept. Test rejection and recollection with a second sample. |
| [Waiting](https://www.figma.com/design/e5oxsftNTFdfRk6jzt8CuI/TBC-Desain?node-id=19-2185) and [testing](https://www.figma.com/design/e5oxsftNTFdfRk6jzt8CuI/TBC-Desain?node-id=19-2505) | `/sampel/[code]` | Start testing, then open the result form with Pemeriksaan Selesai. |
| [Result entry](https://www.figma.com/design/e5oxsftNTFdfRk6jzt8CuI/TBC-Desain?node-id=19-2561) and [PDF attached](https://www.figma.com/design/e5oxsftNTFdfRk6jzt8CuI/TBC-Desain?node-id=153-8972) | `/sampel/[code]` | An explicit result is required even with a PDF. Invalid, Error and No Result allow a retry. |
| [Draft](https://www.figma.com/design/e5oxsftNTFdfRk6jzt8CuI/TBC-Desain?node-id=25-2770) and [submission](https://www.figma.com/design/e5oxsftNTFdfRk6jzt8CuI/TBC-Desain?node-id=49-1913) | `/sampel/[code]/draf` | Review source facts and the PDF, edit the draft, then confirm submission. The assigned Programer can return or approve it from the patient's examination list. |
| [Riwayat Lab](https://www.figma.com/design/e5oxsftNTFdfRk6jzt8CuI/TBC-Desain?node-id=49-1733) | `/riwayat` | Check that only approved reports appear in Laporan Hasil. |

See [the API workflow notes](../api/API_REVISION.md#specimen-workflow-and-figma-alignment) for referral dispatch, reviewer access and PDF handling.
