<script lang="ts">
    import { fromHex } from "$lib/strings";
    import symbols from "$lib/symbols.json";
    import {
        ConnectedButtonGroup,
        Icon,
        Slider,
        ToggleIconButton,
    } from "svelte-m3c";

    let symbolName = $state(symbols[0].name);

    let symbol = $derived(
        symbols.find((s) => s.name === symbolName) ?? symbols[0],
    );

    let progress = $state(0);
    let fill = $state(0);
    let grade = $state(0);
    let opticalSize = $state(24);
    let weight = $state(400);
</script>

{#snippet infolist(title: string, items: string[])}
    <p class="inline-flex gap-1">
        <span class="text-title-m">{title}:</span>
        <span class="text-body-l">
            {#each items as item, index (index)}
                {#if index != 0},
                {/if}
                <span
                    class="rounded-xs bg-surface-container-highest px-1 font-mono"
                >
                    {item}
                </span>
            {/each}
        </span>
    </p>
{/snippet}

{#snippet axis(
    label: string,
    min: number,
    max: number,
    step: number,
    value: number,
    display: string,
    setValue: (value: number) => void,
)}
    <div class="flex w-full flex-col gap-1">
        <div class="flex items-baseline justify-between gap-4">
            <span class="text-title-s">{label}</span>
            <output class="font-mono text-body-m">{display}</output>
        </div>
        <Slider
            containerClass="w-full !min-w-0 max-w-full"
            {max}
            {min}
            onValueChange={(v: number | number[]) =>
                setValue(Array.isArray(v) ? (v[0] ?? min) : v)}
            {step}
            type="single"
            {value}
        />
    </div>
{/snippet}

<div
    style:--fill={fill}
    style:--grad={grade}
    style:--opsz={opticalSize}
    style:--progress={progress}
    style:--wght={weight}
    class="flex w-full max-w-(--breakpoint-medium) flex-col items-center gap-8 px-8"
>
    <Icon class="icon-24" icon={fromHex(symbol.codepoints[0])} />

    <div class="flex w-full max-w-sm flex-col gap-4">
        {@render axis(
            "Progress (PGRS)",
            0,
            100,
            1,
            progress,
            `${progress}`,
            (v) => (progress = v),
        )}
        {@render axis(
            "Fill (FILL)",
            0,
            1,
            0.01,
            fill,
            fill.toFixed(2),
            (v) => (fill = v),
        )}
        {@render axis(
            "Grade (GRAD)",
            -50,
            200,
            1,
            grade,
            `${grade}`,
            (v) => (grade = v),
        )}
        {@render axis(
            "Optical size (opsz)",
            20,
            48,
            1,
            opticalSize,
            `${opticalSize}`,
            (v) => (opticalSize = v),
        )}
        {@render axis(
            "Weight (wght)",
            100,
            700,
            1,
            weight,
            `${weight}`,
            (v) => (weight = v),
        )}
    </div>

    {@render infolist(
        "Codepoints",
        symbol.codepoints.map((c) => c.replace("0x", "U+")),
    )}
    {@render infolist("Ligatures", symbol.ligatures)}

    <ConnectedButtonGroup
        class="overflow-x-auto"
        color="secondary"
        type="single"
        variant="tonal"
        bind:value={() => symbolName, (v) => v && (symbolName = v)}
    >
        {#each symbols as symbol (symbol.name)}
            <ToggleIconButton
                icon={fromHex(symbol.codepoints[0])}
                value={symbol.name}
            />
        {/each}
    </ConnectedButtonGroup>
</div>
