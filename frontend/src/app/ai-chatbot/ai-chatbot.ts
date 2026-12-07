import {
  Component,
  ElementRef,
  ViewChild,
  inject,
  signal
} from '@angular/core';

import {
  FormsModule
} from '@angular/forms';

import {
  HttpClient,
  HttpErrorResponse
} from '@angular/common/http';


// ============================================================
// AI HEALTH GUARDIAN v3.6
// HYBRID INSURANCE CHATBOT
// RULE-BASED + BM25
// ============================================================


// ============================================================
// DATA MODELS
// ============================================================

type ChatRole = 'assistant' | 'user';

type ResponseType =
  | 'general'
  | 'document'
  | 'guidance'
  | 'fallback';


interface ChatSource {
  page: number;
  text: string;
  score: number;
}


interface ChatMessage {
  id: number;
  role: ChatRole;
  content: string;
  timestamp: Date;

  sources?: ChatSource[];
  responseType?: ResponseType;
  disclaimer?: string;
}


interface ChatHistoryMessage {
  role: ChatRole;
  content: string;
}


interface ChatApiResponse {
  question: string;
  answer: string;

  response_type: ResponseType;

  sources: ChatSource[];

  topic: string | null;

  document_used: boolean;

  disclaimer: string;
}


interface QuickQuestion {
  label: string;
  question: string;
}


// ============================================================
// COMPONENT
// ============================================================

@Component({
  selector: 'app-ai-chatbot',
  standalone: true,
  imports: [FormsModule],
  templateUrl: './ai-chatbot.html',
  styleUrl: './ai-chatbot.scss'
})
export class AiChatbot {

  private readonly http = inject(HttpClient);

  private readonly apiUrl =
    'http://localhost:8000/insurance-chatbot/chat';

  private readonly maxFileSize =
    10 * 1024 * 1024;

  private readonly maxQuestionLength = 500;

  private readonly maxHistoryMessages = 10;

  private messageId = 1;


  // ==========================================================
  // CHAT WINDOW STATE
  // ==========================================================

  isOpen = signal(false);

  isTyping = signal(false);

  userMessage = '';


  // ==========================================================
  // DOCUMENT STATE
  // ==========================================================

  selectedPolicyFile = signal<File | null>(null);

  documentError = signal('');


  // ==========================================================
  // API STATE
  // ==========================================================

  chatError = signal('');

  isBackendAvailable = signal(true);


  // ==========================================================
  // INITIAL MESSAGE
  // ==========================================================

  private readonly welcomeMessage: ChatMessage = {
    id: 1,
    role: 'assistant',
    content:
      'Hello! 👋 Welcome to AI Health Guardian.\n\n' +
      'I can explain insurance terms, help you understand ' +
      'claim-related problems, and retrieve relevant ' +
      'information from an uploaded insurance policy.\n\n' +
      'You can ask a general question or upload a policy PDF.',
    timestamp: new Date()
  };


  messages = signal<ChatMessage[]>([
    this.welcomeMessage
  ]);


  // ==========================================================
  // QUICK QUESTIONS
  // ==========================================================

  readonly quickQuestions: QuickQuestion[] = [

    {
      label: '💰 Co-payment',
      question: 'What is co-payment?'
    },

    {
      label: '⏳ Waiting Period',
      question: 'What is a waiting period?'
    },

    {
      label: '📄 Policy',
      question: 'What is my policy waiting period?'
    },

    {
      label: '⚠️ Claim Rejection',
      question: 'My claim was rejected. What should I do?'
    },

    {
      label: '🏥 Hospital Bill',
      question: 'How can I review my hospital bill?'
    },

    {
      label: '📝 Claim Appeal',
      question: 'How do I prepare a claim appeal?'
    }

  ];


  // ==========================================================
  // OPEN / CLOSE CHAT
  // ==========================================================

  toggleChat(): void {

    this.isOpen.update(
      current => !current
    );

    if (this.isOpen()) {
      this.scheduleScroll();
    }
  }


  closeChat(): void {

    this.isOpen.set(false);
  }


  // ==========================================================
  // PDF VALIDATION
  // ==========================================================

  private isValidPdf(file: File): boolean {

    return (
      file.name.toLowerCase().endsWith('.pdf') &&
      (!file.type || file.type === 'application/pdf') &&
      file.size > 0 &&
      file.size <= this.maxFileSize
    );
  }


  // ==========================================================
  // POLICY PDF SELECTION
  // ==========================================================

  onPolicyFileSelected(event: Event): void {

    if (this.isTyping()) {
      return;
    }

    const input =
      event.target as HTMLInputElement;

    const file =
      input.files?.[0] ?? null;

    this.documentError.set('');

    if (!file) {
      return;
    }

    if (!this.isValidPdf(file)) {

      this.documentError.set(
        'Please select a valid PDF under 10 MB.'
      );

      input.value = '';

      return;
    }

    this.selectedPolicyFile.set(file);

    this.addMessage(
      'assistant',
      '📄 Policy selected: ' +
      file.name +
      '\n\nYou can now ask questions about this policy. ' +
      'I will search its contents and show relevant source pages.'
    );
  }


  // ==========================================================
  // REMOVE SELECTED POLICY
  // ==========================================================

  removePolicyFile(): void {

    if (this.isTyping()) {
      return;
    }

    this.selectedPolicyFile.set(null);

    this.documentError.set('');

    this.addMessage(
      'assistant',
      'The selected policy has been removed. ' +
      'You can continue asking general insurance questions.'
    );
  }


  // ==========================================================
  // BUILD CONVERSATION HISTORY
  // ==========================================================

  private buildHistory(): ChatHistoryMessage[] {

    return this.messages()
      .filter(message =>
        message.responseType !== undefined ||
        message.role === 'user'
      )
      .slice(-this.maxHistoryMessages)
      .map(message => ({
        role: message.role,
        content: message.content
      }));
  }


  // ==========================================================
  // SEND MESSAGE
  // ==========================================================

  sendMessage(): void {

    const text = this.userMessage.trim();

    if (
      !text ||
      this.isTyping()
    ) {
      return;
    }

    if (text.length > this.maxQuestionLength) {

      this.chatError.set(
        'Your question must not exceed 500 characters.'
      );

      return;
    }

    this.chatError.set('');

    // Capture previous messages before adding
    // the current user question.
    const history = this.buildHistory();

    this.addMessage(
      'user',
      text
    );

    this.userMessage = '';

    this.isTyping.set(true);

    // ========================================================
    // FORM DATA
    // ========================================================

    const formData = new FormData();

    formData.append(
      'question',
      text
    );

    formData.append(
      'history',
      JSON.stringify(history)
    );

    // Include the selected policy on each request.
    // The current FastAPI endpoint is stateless.

    const policy = this.selectedPolicyFile();

    if (policy) {

      formData.append(
        'policy_file',
        policy,
        policy.name
      );
    }

    // ========================================================
    // FASTAPI REQUEST
    // ========================================================

    this.http.post<ChatApiResponse>(
      this.apiUrl,
      formData
    ).subscribe({

      next: response => {

        this.isBackendAvailable.set(true);

        this.addMessage(
          'assistant',
          response.answer,
          response.sources,
          response.response_type,
          response.disclaimer
        );

        this.isTyping.set(false);

        this.scheduleScroll();
      },

      error: (error: HttpErrorResponse) => {

        this.isTyping.set(false);

        this.handleApiError(error);

        this.scheduleScroll();
      }

    });
  }


  // ==========================================================
  // QUICK QUESTIONS
  // ==========================================================

  askQuickQuestion(question: string): void {

    if (this.isTyping()) {
      return;
    }

    this.userMessage = question;

    this.sendMessage();
  }


  // ==========================================================
  // ADD MESSAGE
  // ==========================================================

  private addMessage(
    role: ChatRole,
    content: string,
    sources: ChatSource[] = [],
    responseType?: ResponseType,
    disclaimer?: string
  ): void {

    this.messageId++;

    const message: ChatMessage = {
      id: this.messageId,
      role,
      content,
      timestamp: new Date(),
      sources,
      responseType,
      disclaimer
    };

    this.messages.update(current => [
      ...current,
      message
    ]);

    this.scheduleScroll();
  }


  // ==========================================================
  // API ERROR HANDLING
  // ==========================================================

  private handleApiError(
    error: HttpErrorResponse
  ): void {

    let message =
      'Unable to process your question. Please try again.';

    if (error.status === 0) {

      this.isBackendAvailable.set(false);

      message =
        'I cannot connect to the AI Health Guardian backend. ' +
        'Please check whether FastAPI is running.';

    } else if (error.status === 400) {

      message =
        this.extractErrorDetail(error) ??
        'The question or conversation history is invalid.';

    } else if (error.status === 413) {

      message =
        'The uploaded PDF exceeds the allowed file size.';

    } else if (error.status === 422) {

      message =
        this.extractErrorDetail(error) ??
        'The uploaded document could not be processed.';

    } else if (error.status >= 500) {

      message =
        'The chatbot backend encountered an error. ' +
        'Please try again later.';
    }

    this.chatError.set(message);

    this.addMessage(
      'assistant',
      message
    );
  }


  // ==========================================================
  // EXTRACT FASTAPI ERROR
  // ==========================================================

  private extractErrorDetail(
    error: HttpErrorResponse
  ): string | null {

    const detail = error.error?.detail;

    if (typeof detail === 'string') {
      return detail;
    }

    return null;
  }


  // ==========================================================
  // SCROLL TO LATEST MESSAGE
  // ==========================================================

  private scheduleScroll(): void {

    setTimeout(() => {
      this.scrollToBottom();
    }, 50);
  }


  private scrollToBottom(): void {

    const container =
      document.getElementById(
        'ai-chat-messages'
      );

    if (container) {

      container.scrollTop =
        container.scrollHeight;
    }
  }


  // ==========================================================
  // CLEAR CHAT
  // ==========================================================

  clearChat(): void {

    if (this.isTyping()) {
      return;
    }

    this.messageId++;

    this.messages.set([
      {
        id: this.messageId,
        role: 'assistant',
        content:
          'Chat cleared! 👋\n\n' +
          'You can ask a general insurance question ' +
          'or continue using your selected policy.',
        timestamp: new Date()
      }
    ]);

    this.chatError.set('');

    this.scheduleScroll();
  }

}