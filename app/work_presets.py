"""Built-in ComfyUI workflows that use local safetensors weights."""
from secrets import randbits


IMAGE = 'Stable Diffusion 1.5 · Image'
VIDEO = 'Wan 2.1 1.3B · Short video'
IMAGE_WEIGHT = 'v1-5-pruned-emaonly.safetensors'
VIDEO_WEIGHT = 'wan2.1_t2v_1.3B_fp16.safetensors'
TEXT_WEIGHT = 'umt5_xxl_fp8_e4m3fn_scaled.safetensors'
VAE_WEIGHT = 'wan_2.1_vae.safetensors'
PROMPT = '{{PASADHI_PROMPT}}'
EXTENSIONS = {IMAGE: '.png', VIDEO: '.mp4'}


def workflow(preset):
    graph = {}

    def node(name, **inputs):
        index = str(len(graph) + 1)
        graph[index] = {'class_type': name, 'inputs': inputs}
        return [index, 0]

    if preset == IMAGE:
        model = node('CheckpointLoaderSimple', ckpt_name=IMAGE_WEIGHT)
        clip, vae = [model[0], 1], [model[0], 2]
        latent = node('EmptyLatentImage', width=512, height=512, batch_size=1)
        cfg, steps, sampler, schedule = 7.0, 20, 'euler', 'normal'
    elif preset == VIDEO:
        model = node('UNETLoader', unet_name=VIDEO_WEIGHT, weight_dtype='default')
        model = node('ModelSamplingSD3', model=model, shift=8.0)
        clip = node('CLIPLoader', clip_name=TEXT_WEIGHT, type='wan')
        vae = node('VAELoader', vae_name=VAE_WEIGHT)
        latent = node('EmptyHunyuanLatentVideo', width=480, height=272, length=49, batch_size=1)
        cfg, steps, sampler, schedule = 6.0, 24, 'uni_pc', 'simple'
    else:
        raise ValueError('Unknown local media model')
    positive = node('CLIPTextEncode', clip=clip, text=PROMPT)
    negative = node('CLIPTextEncode', clip=clip, text='low quality, blurry, distorted')
    samples = node('KSampler', model=model, positive=positive, negative=negative,
                   latent_image=latent, seed=randbits(48), steps=steps, cfg=cfg,
                   sampler_name=sampler, scheduler=schedule, denoise=1.0)
    frames = node('VAEDecode', samples=samples, vae=vae)
    if preset == IMAGE:
        node('SaveImage', images=frames, filename_prefix='pasadhi/image')
    else:
        video = node('CreateVideo', images=frames, fps=16.0)
        node('SaveVideo', video=video, filename_prefix='pasadhi/short', format='mp4')
    return graph


def missing_requirements(graph, metadata):
    missing = set()
    for node in graph.values():
        name = node['class_type']
        if name not in metadata:
            missing.add(f'node {name}')
            continue
        inputs = metadata[name].get('input', {})
        selectors = {**inputs.get('optional', {}), **inputs.get('required', {})}
        for field in ('ckpt_name', 'unet_name', 'clip_name', 'vae_name'):
            if field not in node['inputs']:
                continue
            value = node['inputs'][field]
            options = selectors.get(field, [])
            if not options:
                missing.add(f'loader option {name}.{field}')
            elif isinstance(options[0], list) and value not in options[0]:
                missing.add(value)
            elif options[0] == 'COMBO' and value not in options[1].get('options', []):
                missing.add(value)
    return sorted(missing)
