# Build: docker build -t submission .
# Everything is pinned: base images by digest, Python packages by version, the model by SHA-256.
FROM nvidia/cuda:12.4.1-devel-ubuntu22.04@sha256:da6791294b0b04d7e65d87b7451d6f2390b4d36225ab0701ee7dfec5769829f5 AS build
# Only the Ubuntu package lists are needed.
RUN rm -f /etc/apt/sources.list.d/cuda* && apt-get update && apt-get install -y --no-install-recommends python3-pip python3-dev cmake ninja-build git && rm -rf /var/lib/apt/lists/*
WORKDIR /build
COPY requirements.txt get_model.py ./
# libcuda comes with the GPU driver at run time, so the linker must accept that it is missing here. The image tools are not needed.
# GGML_NATIVE is off so the image also runs on a different CPU. Architecture 75 is the T4.
ENV CMAKE_ARGS="-DGGML_CUDA=on -DGGML_NATIVE=off -DGGML_AVX2=on -DGGML_FMA=on -DGGML_F16C=on -DCMAKE_CUDA_ARCHITECTURES=75 -DLLAVA_BUILD=OFF -DCMAKE_EXE_LINKER_FLAGS=-Wl,--allow-shlib-undefined"
RUN pip3 install --no-cache-dir --prefix=/install -r requirements.txt
RUN python3 get_model.py /models/model.gguf

FROM nvidia/cuda:12.4.1-runtime-ubuntu22.04@sha256:517da2300c184c9999ec203c2665244bdebd3578d12fcc7065e83667932643d9
# Only the Ubuntu package lists are needed.
RUN rm -f /etc/apt/sources.list.d/cuda* && apt-get update && apt-get install -y --no-install-recommends python3 git libgomp1 && rm -rf /var/lib/apt/lists/* \
    && git config --system --add safe.directory '*'
COPY --from=build /install/local/lib/python3.10/dist-packages /usr/local/lib/python3.10/dist-packages
COPY --from=build /models /models
COPY interviewer /app/interviewer
WORKDIR /app
ENV MODEL_PATH=/models/model.gguf PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
ENTRYPOINT ["python3", "-m", "interviewer"]
