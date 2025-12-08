# Backend & AI Service Tips (for RAG Demo)

이 문서는 자바 스프링 부트 백엔드 개발자가 파이썬 + FastAPI 기반의 AI 백엔드로 넘어갈 때
도움이 될 만한 규칙과 팁을 정리한 문서이다.
RAG 테스트를 위해 의도적으로 여러 섹션과 키워드를 풍부하게 넣었다.

---

## 1. 백엔드 아키텍처 기본 원칙

### 1.1 계층 구조

일반적인 백엔드 서비스는 다음과 같은 계층 구조를 따른다.

- **API 계층 (Controller / Router)**
  - HTTP 요청/응답 처리
  - 인증/인가, Request/Response DTO 변환
  - 비즈니스 로직을 직접 구현하지 않는다.
- **Service 계층**
  - 순수 비즈니스 로직
  - 트랜잭션 단위, 도메인 규칙, 유즈케이스 구현
- **Infra 계층 (Repository, 외부 API, Messaging 등)**
  - DB, 캐시, 외부 API 호출, 메시지 브로커 등 I/O 담당
  - 구현체 교체가 가능하도록 인터페이스/포트 패턴 사용

> 원칙: API 계층에서는 비즈니스 로직을 최소화하고,
> Service 계층에서는 인프라 구현체에 직접 의존하지 않도록 한다.

---

## 2. DTO와 계층 분리 규칙

### 2.1 DTO는 계층마다 따로 둔다

- **API DTO (Request/Response)**
  - HTTP API 스펙을 표현
  - 예: `CreateUserRequest`, `UserDetailResponse`
- **Service/Domain DTO**
  - 도메인 로직에 최적화된 구조
  - 예: `CreateUserCommand`, `UserInfo`
- **Infra DTO / Entity**
  - DB 스키마 혹은 외부 API와의 계약을 표현
  - 예: `UserEntity`, `ExternalUserPayload`

규칙:

1. **API DTO를 Infra 계층에 넘기지 않는다.**
   - 잘못된 예: `UserEntity.from(CreateUserRequest req)`
   - 올바른 예: `UserEntity.from(UserInfo info)`
2. **Infra 계층은 API 계층을 모른다고 가정한다.**
   - Infra 계층은 오직 도메인/서비스 모델만 알도록 설계한다.
3. **DTO 변환은 보통 Service 또는 별도 Mapper 계층에서 처리한다.**

### 2.2 예시

- 잘못된 예 (안티 패턴)

```text
Controller -> Service -> Repository
CreateUserRequest -----> Repository.save(CreateUserRequest)
```

- 추천 예시

```text
Controller: CreateUserRequest -> CreateUserCommand
Service: CreateUserCommand -> UserInfo
Infra: UserInfo -> UserEntity
```
이런 계층 분리는 스프링이든 FastAPI든 동일하게 적용할 수 있다.

---

## 3. Spring Boot에서 FastAPI로 전환할 때의 관점 차이

### 3.1 주요 차이

1. **언어**
   - Spring Boot: Java / Kotlin 
   - FastAPI: Python
2. **동시성 모델**
   - Spring MVC: 스레드 기반(블로킹 I/O)
   - Spring WebFlux: 리액티브 논블로킹 (Mono/Flux)
   - FastAPI: async/await 기반 비동기 I/O (Python asyncio)
3. **DI / Bean 관리**
   - Spring: 컨테이너가 Bean 라이프사이클 관리 
   - FastAPI: 의존성 주입 시스템이 있지만, Spring만큼 무거운 컨테이너는 아님 
   - 보통 “모듈 기반 설계 + 함수 기반 DI” 조합으로 해결

### 3.2 공통적으로 유지할 수 있는 것들

- 계층 구조 (API / Service / Infra)
- 트랜잭션 경계, 도메인 서비스 개념 
- DTO 분리, Validation, 에러 핸들링 전략 
- 도메인 주도 설계(DDD)에서 가져온 Aggregate/Value Object 아이디어

---

## 4. AI 백엔드 서비스 구조

### 4.1 핵심 컴포넌트

1. **LLM 클라이언트**
   - 예: Gemini, OpenAI, Ollama 등 
   - 단일 책임: 프롬프트를 받아 LLM 응답을 반환하거나, 스트리밍으로 전달
2. **대화 히스토리 저장소 (Chat History)**
   - DB, Redis, 파일 등 
   - 세션 ID 기준으로 user/assistant 메시지를 저장/조회
3. **오케스트레이션 레이어**
   - LLM 호출 직전/직후의 로직 
   - 프롬프트 구성, RAG, Tool 호출, 후처리 등 
   - LangChain, LangGraph가 이 계층에 해당
4. **API 레이어 (FastAPI Router)**
   - HTTP 요청을 받아 오케스트레이션 레이어를 호출 
   - SSE(Server-Sent Events) 혹은 WebSocket으로 스트리밍 응답을 전송

---

## 5. LangChain과 RAG 개념 정리

### 5.1 LangChain의 역할

- LLM 호출만으로는 부족한 부분(프롬프트 관리, 메모리, Tool 사용, RAG)을 **체인 형태로 쉽게 조합**할 수 있도록 도와주는 파이썬 라이브러리.
- 주요 컨셉:
  - `PromptTemplate` / `ChatPromptTemplate` 
  - `Runnable` / `RunnableSequence` 
  - `MessageHistory` 
  - `VectorStore` / `Retriever`

### 5.2 RAG (Retrieval-Augmented Generation)

RAG는 다음 단계를 거친다.

1. 질문을 임베딩(벡터화) 한다. 
2. 벡터 DB에서 관련 문서(청크)를 K개 검색한다. 
3. 검색된 문서들을 하나의 `context` 문자열로 합친다. 
4. 프롬프트에 `{context}`와 `{question}`을 넣고 LLM을 호출한다. 
5. LLM이 “context를 참고하여” 답변을 생성한다.

핵심 포인트:
- LLM이 모든 지식을 기억할 필요 없이, **외부 지식 저장소(Vector DB)를 참고**하여 동작하도록 만드는 패턴. 
- 모델 교체와 지식 교체를 분리할 수 있다는 장점이 있다.

---

## 6. 세션 관리와 대화 히스토리

### 6.1 세션 식별자(session_id)

- 클라이언트는 보통 다음 중 하나로 세션을 식별한다. 
  - JWT 안에 들어 있는 userId 
  - 프론트에서 생성한 랜덤 UUID 
  - 브라우저 쿠키 혹은 로컬 스토리지에 저장된 임의의 키
- 백엔드는 `session_id`를 기준으로 `chat_history` 테이블에서 과거 대화 목록을 조회해 LangChain에 넘긴다.

### 6.2 DB 기반 메모리 패턴

1. 요청이 들어오면 `session_id`로 DB에서 과거 대화를 조회한다. 
2. `role`과 `content`를 보고 LangChain의 `HumanMessage`, `AIMessage` 리스트로 변환한다. 
3. 이를 프롬프트의 `history`에 주입한다. 
4. LLM 응답이 끝나면, user/assistant 메시지를 다시 DB에 저장한다.

이렇게 하면 서버가 재시작되어도 히스토리가 유지되며, LangChain의 in-memory MessageHistory 대신 DB를 단일 소스로 사용할 수 있다.

---

## 7. 스트리밍 응답(SSE) 설계 팁
### 7.1 SSE 기본 형식
SSE는 일반적으로 다음과 같은 텍스트 스트림 형식을 사용한다.

```text
data: 첫 번째 청크 텍스트

data: 두 번째 청크 텍스트

data: 세 번째 청크 텍스트

event: done
data: [DONE]
```
- 청크 사이에는 빈 줄이 하나 들어간다.
- `event: done` + `data: [DONE]` 패턴으로 스트림 종료를 명시하는 것이 흔한 관례이다.

### 7.2 백엔드 구현 팁

- FastAPI에서는 `StreamingResponse`와 `async generator`를 조합하여 구현한다. 
- LLM 스트리밍 인터페이스(`astream`)에서 받은 각 토큰/청크를
- 곧바로 SSE 형식의 문자열로 감싸서 `yield` 한다.
- 에러 발생 시에는:
  - 스트림을 조용히 끊거나 
  - 별도의 `event: error` 형식으로 보내고 종료하는 전략을 선택한다.

---

## 8. 자주 물어볼 수 있는 질문 예시
이 섹션은 RAG 테스트를 위해 의도적으로 여러 질문 패턴을 담아 둔 예시이다.
1. DTO 계층 분리에 대한 규칙을 한 번 정리해 줄래? 
2. Spring Boot에서 FastAPI로 이전할 때 유지할 수 있는 공통 아키텍처 개념은 뭐가 있어? 
3. RAG가 뭐고, 단순 LLM 호출과 비교했을 때 어떤 장점이 있는지 설명해 줘. 
4. 세션 ID와 DB 기반 대화 히스토리 메모리 구조를 설계 측면에서 정리해 줄래? 
5. SSE로 LLM 스트리밍을 구현할 때 주의할 점은 무엇인지 알려 줘. 
6. LangChain을 “LLM 오케스트레이션 레이어”라고 부르는 이유는 뭐야? 
7. 백엔드 계층을 Controller / Service / Infra로 나누었을 때 각각의 역할을 다시 설명해 줘. 
8. 이 문서에서 말한 RAG 패턴을 내 AI 프로젝트에 도입하려면 어떤 단계를 거치면 좋을까?

---

## 9. 정리
- 백엔드 아키텍처의 본질은 언어나 프레임워크가 바뀌어도 크게 달라지지 않는다.
- DTO 계층 분리, Service/Infra 분리, 세션/메모리 설계는 자바 스프링이든 파이썬 FastAPI든 그대로 적용할 수 있다.
- LangChain과 RAG는 “LLM을 서비스에 안전하게 녹여 넣기 위한 설계 도구”로 이해하는 것이 좋다.
- 이 문서는 RAG 데모를 위한 지식 베이스이면서, 실제로도 백엔드/AI 서비스를 만들 때 다시 참고할 수 있는 지침서이다.


---

이제 다음 단계는:

1. `./data/backend_tips.md` 파일로 저장
2. RAG 스트리밍 API (`/api/ai/langchain-rag/stream`) 연결
3. 예를 들어 이런 질문으로 테스트:

   - `"backend_tips.md 문서에서 DTO 계층 분리에 대한 부분만 요약해줘"`
   - `"세션 ID와 DB 기반 메모리 설계를 설명해줘"`

테스트하다가 RAG 응답이 문서 내용을 잘 참고하는지, hallucination이 줄어드는지 같이 확인해 보면 좋습니다.
::contentReference[oaicite:0]{index=0}
