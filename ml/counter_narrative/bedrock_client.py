import asyncio
import json
import os
from typing import Any, Dict, Optional

import boto3
from botocore.exceptions import (BotoCoreError, ClientError,
                                 ConnectTimeoutError, CredentialRetrievalError,
                                 EndpointConnectionError, NoCredentialsError,
                                 PartialCredentialsError, ReadTimeoutError)

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

from ml.counter_narrative.config import CounterNarrativeConfig, config
from ml.counter_narrative.schemas import EvidenceSet


class BedrockError(Exception):
    """Base exception for Bedrock client errors."""

    pass


class BedrockConfigurationError(BedrockError):
    """Raised when AWS or Bedrock configuration is missing or invalid."""

    pass


class BedrockAuthenticationError(BedrockError):
    """Raised when AWS authentication or credentials fail."""

    pass


class BedrockModelAccessError(BedrockError):
    """Raised when model access is denied or model ID is invalid/not found."""

    pass


class BedrockThrottlingError(BedrockError):
    """Raised when request is throttled or rate-limited."""

    pass


class BedrockInvocationError(BedrockError):
    """Raised when Bedrock model invocation fails."""

    pass


class BedrockClient:
    """Interface and abstraction layer for Amazon Bedrock foundation model interactions."""

    def __init__(
        self,
        configuration: Optional[CounterNarrativeConfig] = None,
        region_name: Optional[str] = None,
        model_id: Optional[str] = None,
    ):
        self.config = configuration or config
        self.region = (
            region_name
            or os.getenv("AWS_REGION")
            or getattr(self.config, "aws_region", None)
            or "us-east-1"
        )
        self.model_id = (
            model_id
            or os.getenv("BEDROCK_MODEL_ID")
            or getattr(self.config, "bedrock_model_id", None)
            or ""
        )
        self._client = None

    def _get_client(self):
        """Lazily initialize and return the boto3 Bedrock Runtime client."""
        if self._client is not None:
            return self._client

        if not self.region:
            raise BedrockConfigurationError("AWS region is not configured.")
        if not self.model_id:
            raise BedrockConfigurationError("Bedrock model ID is not configured.")

        try:
            session = boto3.Session(region_name=self.region)
            self._client = session.client("bedrock-runtime")
            return self._client
        except (
            NoCredentialsError,
            PartialCredentialsError,
            CredentialRetrievalError,
        ):
            raise BedrockAuthenticationError(
                "AWS credentials missing or incomplete."
            ) from None
        except Exception:
            raise BedrockConfigurationError(
                "Failed to initialize Bedrock Runtime client."
            ) from None

    def _extract_text_from_converse_response(self, response: Dict[str, Any]) -> str:
        """Extract string response from Bedrock Converse API response."""
        try:
            output = response.get("output", {})
            message = output.get("message", {})
            content = message.get("content", [])

            text_blocks = []
            reasoning_blocks = []

            for block in content:
                if isinstance(block, dict):
                    if "text" in block and block["text"]:
                        text_blocks.append(block["text"])
                    elif "reasoningContent" in block:
                        r_text = (
                            block["reasoningContent"]
                            .get("reasoningText", {})
                            .get("text", "")
                        )
                        if r_text:
                            reasoning_blocks.append(r_text)

            if text_blocks:
                return "".join(text_blocks).strip()
            elif reasoning_blocks:
                return "".join(reasoning_blocks).strip()

            raise BedrockInvocationError("No text content found in Bedrock response.")
        except Exception as e:
            if isinstance(e, BedrockError):
                raise
            raise BedrockInvocationError(
                "Failed to parse Bedrock response structure."
            ) from None

    def _invoke_model_fallback(
        self,
        client: Any,
        prompt: str,
        system_prompt: Optional[str],
        max_tokens: int,
        temperature: float,
    ) -> str:
        """Fallback invocation method using model-specific body payloads."""
        model_id_lower = self.model_id.lower()

        if "anthropic" in model_id_lower:
            body = {
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": max_tokens,
                "temperature": temperature,
                "messages": [{"role": "user", "content": prompt}],
            }
            if system_prompt:
                body["system"] = system_prompt
        elif "meta" in model_id_lower or "llama" in model_id_lower:
            full_prompt = f"{system_prompt}\n\n{prompt}" if system_prompt else prompt
            body = {
                "prompt": full_prompt,
                "max_gen_len": max_tokens,
                "temperature": temperature,
            }
        elif "amazon.titan" in model_id_lower:
            full_prompt = f"{system_prompt}\n\n{prompt}" if system_prompt else prompt
            body = {
                "inputText": full_prompt,
                "textGenerationConfig": {
                    "maxTokenCount": max_tokens,
                    "temperature": temperature,
                },
            }
        elif "amazon.nova" in model_id_lower:
            body = {
                "messages": [{"role": "user", "content": [{"text": prompt}]}],
                "inferenceConfig": {
                    "max_new_tokens": max_tokens,
                    "temperature": temperature,
                },
            }
            if system_prompt:
                body["system"] = [{"text": system_prompt}]
        else:
            body = {
                "messages": [{"role": "user", "content": [{"text": prompt}]}],
                "max_tokens": max_tokens,
                "temperature": temperature,
            }

        try:
            response = client.invoke_model(
                modelId=self.model_id,
                contentType="application/json",
                accept="application/json",
                body=json.dumps(body),
            )
            response_body = json.loads(response["body"].read().decode("utf-8"))

            if "anthropic" in model_id_lower:
                content = response_body.get("content", [])
                if content and isinstance(content, list) and "text" in content[0]:
                    return content[0]["text"].strip()
            elif "meta" in model_id_lower or "llama" in model_id_lower:
                return response_body.get("generation", "").strip()
            elif "amazon.titan" in model_id_lower:
                results = response_body.get("results", [])
                if results and "outputText" in results[0]:
                    return results[0]["outputText"].strip()
            elif "amazon.nova" in model_id_lower:
                output = (
                    response_body.get("output", {})
                    .get("message", {})
                    .get("content", [])
                )
                if output and "text" in output[0]:
                    return output[0]["text"].strip()

            if "text" in response_body:
                return str(response_body["text"]).strip()
            elif "completion" in response_body:
                return str(response_body["completion"]).strip()

            raise BedrockInvocationError("Unsupported model response structure.")
        except ClientError as e:
            error_code = e.response.get("Error", {}).get("Code", "")
            error_msg = e.response.get("Error", {}).get("Message", "")
            raise BedrockInvocationError(
                f"Bedrock fallback invocation failed [{error_code}]: {error_msg}"
            ) from None
        except Exception as e:
            if isinstance(e, BedrockError):
                raise
            raise BedrockInvocationError(
                "Failed to decode or parse fallback response."
            ) from None

    def invoke_model_sync(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: int = 1024,
        temperature: float = 0.0,
    ) -> str:
        """Synchronous invocation of Amazon Bedrock foundation model."""
        if not prompt or not prompt.strip():
            raise BedrockInvocationError("Prompt cannot be empty.")

        client = self._get_client()

        messages = [
            {
                "role": "user",
                "content": [{"text": prompt}],
            }
        ]
        system_config = [{"text": system_prompt}] if system_prompt else []
        inference_config = {
            "maxTokens": max_tokens,
            "temperature": temperature,
        }

        try:
            kwargs = {
                "modelId": self.model_id,
                "messages": messages,
                "inferenceConfig": inference_config,
            }
            if system_config:
                kwargs["system"] = system_config

            response = client.converse(**kwargs)
            return self._extract_text_from_converse_response(response)

        except ClientError as e:
            error_code = e.response.get("Error", {}).get("Code", "")
            error_msg = e.response.get("Error", {}).get("Message", "")

            if error_code in ("AccessDeniedException", "UnauthorizedException"):
                raise BedrockAuthenticationError(
                    f"Bedrock access denied: {error_code}"
                ) from None
            elif error_code in ("ResourceNotFoundException", "ModelNotReadyException"):
                raise BedrockModelAccessError(
                    f"Bedrock model '{self.model_id}' access failed or model not found."
                ) from None
            elif error_code in (
                "ThrottlingException",
                "TooManyRequestsException",
                "ProvisionedThroughputExceededException",
            ):
                raise BedrockThrottlingError("Bedrock request throttled.") from None
            elif error_code == "ValidationException":
                return self._invoke_model_fallback(
                    client, prompt, system_prompt, max_tokens, temperature
                )
            else:
                raise BedrockInvocationError(
                    f"Bedrock invocation error [{error_code}]: {error_msg}"
                ) from None

        except (
            EndpointConnectionError,
            ConnectTimeoutError,
            ReadTimeoutError,
        ):
            raise BedrockInvocationError(
                "Bedrock network connection or timeout error."
            ) from None

        except (
            NoCredentialsError,
            PartialCredentialsError,
            CredentialRetrievalError,
        ):
            raise BedrockAuthenticationError(
                "AWS credentials missing or incomplete."
            ) from None

        except BotoCoreError:
            raise BedrockInvocationError(
                "AWS SDK error during Bedrock invocation."
            ) from None

        except Exception as e:
            if isinstance(e, BedrockError):
                raise
            raise BedrockInvocationError(
                f"Unexpected error during Bedrock invocation: {type(e).__name__}"
            ) from None

    async def invoke_model(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: int = 1024,
        temperature: float = 0.0,
    ) -> str:
        """Async interface method to invoke Bedrock foundation model without blocking the event loop."""
        return await asyncio.to_thread(
            self.invoke_model_sync,
            prompt,
            system_prompt,
            max_tokens,
            temperature,
        )

    async def verify_evidence(
        self,
        claim: str,
        evidence_set: EvidenceSet,
        prompt_template: str,
    ) -> str:
        """Interface method to submit claim and evidence set for Bedrock verification."""
        evidence_str = (
            evidence_set.model_dump_json()
            if hasattr(evidence_set, "model_dump_json")
            else str(evidence_set)
        )
        formatted_prompt = prompt_template.format(claim=claim, evidence=evidence_str)
        return await self.invoke_model(prompt=formatted_prompt)
